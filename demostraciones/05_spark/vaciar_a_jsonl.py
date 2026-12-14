"""Demo 05 (paso 1) - RabbitMQ -> ficheros JSON Lines (zona de aterrizaje del data lake).

Spark no trae un conector oficial para RabbitMQ, así que usamos un patrón habitual:
un consumidor vacía la cola en lotes y deja ficheros en datos/aterrizaje/ (en producción
sería HDFS o un almacenamiento de objetos). Spark Structured Streaming vigila esa carpeta.

El ack se hace DESPUÉS de cerrar el fichero del lote. Cada fichero se escribe con nombre
temporal (empieza por '.') y se renombra al terminar, para que Spark nunca lea ficheros a medias.

Uso:  python demostraciones/05_spark/vaciar_a_jsonl.py [--lote 100] [--idle 3]
"""
import argparse
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import conectar  # noqa: E402

ATERRIZAJE = Path(__file__).resolve().parents[2] / "datos" / "aterrizaje"


def volcar(lote, lineas, n):
    ATERRIZAJE.mkdir(parents=True, exist_ok=True)
    final = ATERRIZAJE / f"pedidos-{int(time.time() * 1000)}-{n:04d}.jsonl"
    temporal = final.with_name("." + final.name + ".tmp")
    temporal.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    os.replace(temporal, final)
    return final.name


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lote", type=int, default=100)
    ap.add_argument("--idle", type=float, default=3.0)
    args = ap.parse_args()

    conn = conectar()
    ch = conn.channel()
    ch.queue_declare("pedidos.clean", durable=True)
    ch.basic_qos(prefetch_count=args.lote)

    lineas, ultimo_tag, ficheros, total = [], None, 0, 0
    for metodo, _p, cuerpo in ch.consume("pedidos.clean", inactivity_timeout=args.idle):
        if metodo is None:
            break
        lineas.append(cuerpo.decode("utf-8"))
        ultimo_tag = metodo.delivery_tag
        if len(lineas) >= args.lote:
            ficheros += 1
            print("escrito", volcar(args.lote, lineas, ficheros))
            ch.basic_ack(ultimo_tag, multiple=True)  # confirma todo el lote
            total += len(lineas)
            lineas = []
    if lineas:
        ficheros += 1
        print("escrito", volcar(args.lote, lineas, ficheros))
        ch.basic_ack(ultimo_tag, multiple=True)
        total += len(lineas)
    ch.cancel()
    conn.close()
    print(f"{total} pedidos volcados en {ficheros} ficheros dentro de {ATERRIZAJE}")


if __name__ == "__main__":
    main()
