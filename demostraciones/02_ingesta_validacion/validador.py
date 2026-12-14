"""Demo 02 - Consumidor validador: limpia los pedidos o los manda a la DLQ.

Por cada mensaje de 'pedidos.raw':
  - válido    -> se publica el pedido normalizado en 'pedidos.clean' y se hace ack
  - repetido  -> se hace ack sin reenviarlo (idempotencia)
  - inválido  -> basic_nack(requeue=False): RabbitMQ lo reenvía a la DLX -> 'pedidos.dlq'

Uso:  python demostraciones/02_ingesta_validacion/validador.py [--idle 3]
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import pika

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import conectar  # noqa: E402
from topologia import declarar  # noqa: E402
from validacion import Deduplicador, PedidoInvalido, normalizar, parsear  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--idle", type=float, default=3.0,
                    help="segundos sin mensajes tras los que el script termina")
    args = ap.parse_args()

    conn = conectar()
    ch = conn.channel()  # canal de consumo
    declarar(ch)
    ch.basic_qos(prefetch_count=50)  # máximo de mensajes sin ack por consumidor
    pub = conn.channel()  # canal aparte para publicar con confirmaciones
    pub.confirm_delivery()

    dedup = Deduplicador()
    cuenta = Counter()
    motivos = Counter()

    for metodo, _props, cuerpo in ch.consume("pedidos.raw", inactivity_timeout=args.idle):
        if metodo is None:  # timeout de inactividad: la cola está vacía
            break
        try:
            pedido = normalizar(parsear(cuerpo))
        except PedidoInvalido as e:
            cuenta["rechazados"] += 1
            motivos[str(e).split(":")[0]] += 1
            ch.basic_nack(metodo.delivery_tag, requeue=False)  # -> DLX -> pedidos.dlq
            continue

        if dedup.es_repetido(pedido["order_id"]):
            cuenta["duplicados"] += 1
            ch.basic_ack(metodo.delivery_tag)
            continue

        pub.basic_publish(
            "tr.ingesta", "pedido.limpio", json.dumps(pedido).encode(),
            properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"),
        )
        ch.basic_ack(metodo.delivery_tag)  # ack DESPUÉS de publicar el resultado
        cuenta["limpios"] += 1

    ch.cancel()
    conn.close()
    print("Resumen:", dict(cuenta))
    if motivos:
        print("Motivos de rechazo:", dict(motivos))


if __name__ == "__main__":
    main()
