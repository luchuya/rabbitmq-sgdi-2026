"""Lógica pura de validación y normalización de pedidos (sin RabbitMQ).

Separada del consumidor para poder probarla con tests unitarios.
Es el "preprocesamiento" del Tema 2: parsear, validar esquema, normalizar y deduplicar.
"""
import json
from collections import OrderedDict
from datetime import datetime

CAMPOS = ("order_id", "cliente", "concierto", "ciudad", "entradas", "precio_unit", "fecha")
FORMATOS_FECHA = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y")
MAX_ENTRADAS = 8


class PedidoInvalido(ValueError):
    """El mensaje no se puede aprovechar: irá a la Dead Letter Queue."""


def parsear(cuerpo: bytes) -> dict:
    try:
        datos = json.loads(cuerpo)
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise PedidoInvalido(f"JSON roto: {e}") from e
    if not isinstance(datos, dict):
        raise PedidoInvalido("el JSON no es un objeto")
    faltan = [c for c in CAMPOS if c not in datos]
    if faltan:
        raise PedidoInvalido(f"faltan campos: {', '.join(faltan)}")
    return datos


def _fecha_iso(valor) -> str:
    for formato in FORMATOS_FECHA:
        try:
            return datetime.strptime(str(valor).strip(), formato).date().isoformat()
        except ValueError:
            continue
    raise PedidoInvalido(f"fecha no reconocida: {valor!r}")


def normalizar(datos: dict) -> dict:
    """Devuelve el pedido limpio o lanza PedidoInvalido."""
    try:
        entradas = int(datos["entradas"])
        precio = float(datos["precio_unit"])
    except (TypeError, ValueError) as e:
        raise PedidoInvalido(f"entradas/precio no numéricos: {e}") from e
    if not 1 <= entradas <= MAX_ENTRADAS:
        raise PedidoInvalido(f"entradas fuera de rango (1-{MAX_ENTRADAS}): {entradas}")
    if precio <= 0:
        raise PedidoInvalido(f"precio no positivo: {precio}")
    ciudad = str(datos["ciudad"]).strip().title()
    concierto = str(datos["concierto"]).strip().lower()
    if not ciudad or not concierto:
        raise PedidoInvalido("ciudad o concierto vacíos")
    return {
        "order_id": str(datos["order_id"]),
        "cliente": str(datos["cliente"]).strip(),
        "concierto": concierto,
        "ciudad": ciudad,
        "entradas": entradas,
        "precio_unit": round(precio, 2),
        "total": round(entradas * precio, 2),
        "fecha": _fecha_iso(datos["fecha"]),
    }


class Deduplicador:
    """Recuerda los últimos N order_id. RabbitMQ entrega 'al menos una vez',
    así que el consumidor debe tolerar repeticiones (idempotencia)."""

    def __init__(self, capacidad: int = 100_000):
        self._vistos = OrderedDict()
        self._capacidad = capacidad

    def es_repetido(self, order_id: str) -> bool:
        if order_id in self._vistos:
            return True
        self._vistos[order_id] = None
        if len(self._vistos) > self._capacidad:
            self._vistos.popitem(last=False)
        return False
