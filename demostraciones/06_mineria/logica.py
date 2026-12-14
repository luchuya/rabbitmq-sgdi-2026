"""Lógica pura de la demo 06 (sin RabbitMQ): detección de bots, sentimiento y puntuación.

Importante para la defensa: son técnicas SENCILLAS pensadas para ilustrar el patrón
"broker + consumidores analíticos". En producción se sustituirían por modelos entrenados
(p. ej. los de HuggingFace para sentimiento, o modelos de detección de anomalías).
"""
import math
import re
import unicodedata
from collections import defaultdict, deque


# ----------------------------------------------------------------------------- fraude
class DetectorRafaga:
    """Marca una IP cuando hace >= `umbral` compras en `ventana` segundos
    (ventana deslizante calculada con la marca de tiempo del evento)."""

    def __init__(self, umbral: int = 20, ventana: float = 60.0, silencio: float = 300.0):
        self.umbral, self.ventana, self.silencio = umbral, ventana, silencio
        self._por_ip = defaultdict(deque)
        self._ultima_alerta = {}

    def procesar(self, ip: str, ts: float):
        """Devuelve un dict de alerta o None."""
        cola = self._por_ip[ip]
        cola.append(ts)
        while cola and cola[0] < ts - self.ventana:
            cola.popleft()
        if len(cola) >= self.umbral:
            ultima = self._ultima_alerta.get(ip)
            if ultima is None or ts - ultima >= self.silencio:  # no repetir la alerta en bucle
                self._ultima_alerta[ip] = ts
                return {"ip": ip, "compras_en_ventana": len(cola), "ventana_s": self.ventana}
        return None


# -------------------------------------------------------------------------- sentimiento
POSITIVAS = {"increible", "genial", "brutal", "espectacular", "perfecto", "recomendable",
             "emocionante", "mejor", "fantastico", "inolvidable", "buenisimo", "bueno"}
NEGATIVAS = {"horrible", "malo", "pesimo", "caro", "desastre", "estafa", "decepcionante",
             "lento", "sucio", "peor", "fatal", "cancelado", "colas"}
NEGACIONES = {"no", "nunca", "jamas", "ni"}


def _limpiar(texto: str):
    sin_tildes = unicodedata.normalize("NFD", texto.lower())
    sin_tildes = "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-zñ]+", sin_tildes)


def sentimiento(texto: str):
    """Devuelve (puntuación, etiqueta). Léxico + negación simple ('no estuvo bueno' -> negativo)."""
    palabras = _limpiar(texto)
    puntos = 0
    for i, p in enumerate(palabras):
        valor = 1 if p in POSITIVAS else -1 if p in NEGATIVAS else 0
        # una negación en las 2 palabras anteriores invierte la polaridad ("no estuvo bueno")
        if valor and any(w in NEGACIONES for w in palabras[max(0, i - 2):i]):
            valor = -valor
        puntos += valor
    etiqueta = "positiva" if puntos > 0 else "negativa" if puntos < 0 else "neutra"
    return puntos, etiqueta


# ------------------------------------------------------------------------- RPC (modelo)
def prob_agotado(demanda_ultima_hora: int, entradas_restantes: int, precio: float) -> float:
    """Modelo de juguete (regresión logística con coeficientes fijados a mano) que estima
    la probabilidad de que un concierto se agote. Sirve solo para ilustrar el patrón RPC."""
    z = -2.0 + 0.004 * demanda_ultima_hora - 0.01 * entradas_restantes - 0.01 * (precio - 40)
    return round(1 / (1 + math.exp(-z)), 4)
