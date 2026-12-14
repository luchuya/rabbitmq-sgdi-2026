"""Genera un video instructivo (MP4, sin audio) a partir de las salidas reales de las demos."""
import sys
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

R = Path(sys.argv[1])
E = R / "evidencias"
SALIDA = Path(sys.argv[2])
W, H, FPS = 1280, 720, 12
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANSB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f_mono = ImageFont.truetype(MONO, 17)
f_t = ImageFont.truetype(SANSB, 44)
f_s = ImageFont.truetype(SANS, 26)
f_small = ImageFont.truetype(SANS, 20)
f_bar = ImageFont.truetype(SANSB, 22)
BG, NARANJA, BLANCO, GRIS, VERDE = (24, 26, 33), (255, 102, 0), (235, 235, 235), (150, 155, 165), (110, 220, 130)

writer = imageio.get_writer(str(SALIDA), fps=FPS, codec="libx264", quality=7,
                            macro_block_size=8, ffmpeg_params=["-pix_fmt", "yuv420p"])


def emitir(img, segundos):
    arr = np.asarray(img)
    for _ in range(max(1, int(segundos * FPS))):
        writer.append_data(arr)


def tarjeta(titulo, lineas, seg=5, etiqueta=None):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 8], fill=NARANJA)
    if etiqueta:
        d.text((80, 120), etiqueta, font=f_bar, fill=NARANJA)
    d.text((80, 160), titulo, font=f_t, fill=BLANCO)
    y = 250
    for l in lineas:
        color = VERDE if l.startswith("✔") else BLANCO if not l.startswith("$") else NARANJA
        fuente = f_mono if l.startswith("$") else f_s
        d.text((80, y), l, font=fuente, fill=color)
        y += 44
    d.text((80, H - 50), "RabbitMQ · SGDI 2026/27 · UCM · Caso TicketRush", font=f_small, fill=GRIS)
    emitir(img, seg)


def terminal(cabecera, comando, salida, nota="", seg_final=6):
    lineas = [l.rstrip() for l in salida.splitlines() if l.strip()]
    MAX = 27
    if len(lineas) > MAX:
        lineas = lineas[:MAX - 1] + ["  [...]"]
    lineas = [l[:118] for l in lineas]

    def dibujar(n_cmd, n_lin):
        img = Image.new("RGB", (W, H), (12, 12, 12))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, W, 44], fill=(40, 42, 50))
        d.text((16, 10), cabecera, font=f_bar, fill=NARANJA)
        if nota:
            d.rectangle([0, H - 46, W, H], fill=(40, 42, 50))
            d.text((16, H - 36), nota, font=f_small, fill=VERDE)
        y = 58
        d.text((16, y), "PS> " + comando[:n_cmd], font=f_mono, fill=(255, 210, 120))
        y += 24
        for l in lineas[:n_lin]:
            col = VERDE if any(k in l for k in ("SIN PÉRDIDAS", "OK", "ALERTA", "Respuesta")) else BLANCO
            d.text((16, y), l, font=f_mono, fill=col)
            y += 21
        return img

    for i in range(0, len(comando) + 1, 3):   # efecto de tecleo
        emitir(dibujar(i, 0), 1 / FPS)
    emitir(dibujar(len(comando), 0), 0.6)
    paso = max(1, len(lineas) // 30)
    for n in range(1, len(lineas) + 1, paso):
        emitir(dibujar(len(comando), n), 0.12)
    emitir(dibujar(len(comando), len(lineas)), seg_final)


def leer(nombre):
    return (E / nombre).read_text(encoding="utf-8", errors="replace")


tarjeta("RabbitMQ: mensajería fiable", [
    "Trabajo final · Sistemas de Gestión de Datos y de la Información",
    "Video instructivo: cómo levantar el entorno y ejecutar las 6 demos",
    "y las pruebas unitarias, con las salidas reales obtenidas.",
], 6, "MÁSTER EN INGENIERÍA INFORMÁTICA · UCM")

tarjeta("Paso 0 · Preparar el entorno", [
    "Requisitos: Docker Desktop, Python 3.10+, Java 17+ (solo demo 05)",
    "$ docker compose up -d",
    "$ python -m venv .venv ; .\\.venv\\Scripts\\Activate.ps1",
    "$ pip install -r requirements.txt",
    "Panel: http://localhost:15672  (sgdi / sgdi123)",
], 8, "PREPARACIÓN")

terminal("Pruebas unitarias", "python -m unittest discover -s pruebas -v", leer("00_pruebas.txt"),
         "✔ 11 pruebas OK: validación, deduplicación, fraude, sentimiento y modelo RPC")

tarjeta("Demo 01 · Los 4 tipos de exchange", [
    "direct: coincidencia exacta de la routing key",
    "fanout: copia a todas las colas enlazadas",
    "topic: patrones con * y #     headers: enruta por atributos",
], 5, "FUNDAMENTOS")
terminal("Demo 01 · Exchanges", "python demostraciones/01_intercambios/demo_intercambios.py",
         leer("01_intercambios.txt"), "✔ Cada mensaje cae en las colas esperadas; los no enrutables vuelven al productor")

tarjeta("Demo 02 · Ingesta, validación y DLQ", [
    "Un productor simula 300 pedidos web (15 % corruptos, 5 % duplicados)",
    "El validador limpia, normaliza y deduplica",
    "Los pedidos inválidos van a la Dead Letter Queue",
], 5, "CAPTURA Y PREPROCESAMIENTO")
terminal("Demo 02 · Ingesta y validación", "productor_web.py ; validador.py ; estado_colas.py --dlq 5",
         leer("02_ingesta_validacion.txt"), "✔ 303 = 254 limpios + 46 a la DLQ + 3 duplicados descartados")

tarjeta("Demo 03 · Tipos de cola y MongoDB", [
    "classic y quorum: el mensaje se borra al consumirse",
    "stream: es un log, se puede releer",
    "Consumidor que vuelca pedidos limpios a MongoDB con upsert",
], 5, "ALMACENAMIENTO · NoSQL")
terminal("Demo 03 · Persistencia", "tipos_de_cola.py ; consumidor_mongo.py", leer("03_persistencia.txt"),
         "✔ 254 mensajes de la cola = 254 documentos en ticketrush.pedidos")

tarjeta("Demo 04 · Clúster de 3 nodos", [
    "$ docker compose down",
    "$ docker compose -f docker-compose.cluster.yml up -d",
    "Quorum queue replicada en 3 nodos (Raft)",
    "Tumbamos un nodo mientras se publica: ¿se pierde algo?",
], 6, "BASES DE DATOS DISTRIBUIDAS")
terminal("Demo 04 · Estado del clúster", "docker exec rabbit1 rabbitmq-diagnostics cluster_status",
         "\n".join(l for l in leer("04_cluster_status.txt").splitlines()
                   if "rabbit@" in l or l.strip() in ("Disk Nodes", "Running Nodes")),
         "✔ 3 nodos en ejecución")
terminal("Demo 04 · Caída del líder (docker stop rabbit1)", "publicador_cluster.py  +  docker stop rabbit1",
         leer("04b_publicador_caida_lider.txt") + "\n\nquorum_status tras la caída:\n" +
         "\n".join(" ".join(l.replace("x", " ").split()[:3]) for l in leer("04b_quorum_tras_caida.txt").splitlines()),
         "✔ El publicador reconecta a otro nodo y rabbit3 pasa a ser líder")
terminal("Demo 04 · Auditoría de integridad", "consumidor_cluster.py --esperados 150",
         leer("04b_consumidor.txt"), "✔ 150 recibidos, 0 huecos, 0 duplicados: SIN PÉRDIDAS")

tarjeta("Demo 05 · RabbitMQ + Spark", [
    "La cola se vacía en ficheros JSONL (zona de aterrizaje)",
    "Spark agrega ventas por ciudad y concierto",
    "Modo --batch escribe Parquet; modo streaming con Structured Streaming",
], 5, "BIG DATA")
terminal("Demo 05 · Spark", "vaciar_a_jsonl.py ; analitica_spark.py --batch",
         leer("05_spark.txt").split("### analitica_spark.py (streaming)")[0],
         "✔ Agregados por ciudad/concierto y Parquet escrito")

tarjeta("Demo 06 · Minería en tiempo real", [
    "Detector de fraude: ráfagas de compras desde una misma IP",
    "Análisis de sentimiento de reseñas",
    "Patrón RPC: predicción de si un concierto se agota",
], 5, "MINERÍA DE DATOS")
terminal("Demo 06 · Fraude y sentimiento", "productor_eventos.py ; detector_fraude.py ; analizador_resenas.py",
         leer("06_mineria.txt"), "✔ Se detecta el bot (IP 203.0.113.77) y se clasifican las 7 reseñas")
terminal("Demo 06 · Suscriptor de alertas (topic)", "ver_alertas.py", leer("06_ver_alertas.txt"),
         "✔ Las alertas llegan por el exchange topic tr.alertas")
terminal("Demo 06 · RPC", "servidor_rpc.py  +  cliente_rpc.py", leer("06_rpc.txt"),
         "✔ Alta demanda: 56 % · Baja demanda: 0,14 %")

tarjeta("Conclusiones", [
    "1. RabbitMQ mueve los datos; MongoDB los guarda y Spark los analiza.",
    "2. Bien configurado, no pierde mensajes: lo vimos al apagar un nodo.",
    "3. Las 11 pruebas y las 6 demos se ejecutan correctamente.",
    "",
    "Código y pasos para repetirlo:",
    "github.com/luchuya/rabbitmq-sgdi-2026",
], 8)

writer.close()
print("video:", SALIDA)
