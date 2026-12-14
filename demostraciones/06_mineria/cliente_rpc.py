"""Demo 06 - Patrón RPC (cliente).

Uso:  python demostraciones/06_mineria/cliente_rpc.py --demanda 900 --restantes 120 --precio 55
"""
import argparse
import json
import sys
import uuid
from pathlib import Path

import pika

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import conectar  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demanda", type=int, default=900, help="compras en la última hora")
    ap.add_argument("--restantes", type=int, default=120, help="entradas que quedan")
    ap.add_argument("--precio", type=float, default=55.0)
    args = ap.parse_args()

    conn = conectar()
    ch = conn.channel()
    cola_respuesta = ch.queue_declare("", exclusive=True).method.queue
    corr_id = str(uuid.uuid4())
    ch.basic_publish(
        "", "rpc.prediccion",
        json.dumps({"demanda_ultima_hora": args.demanda,
                    "entradas_restantes": args.restantes, "precio": args.precio}).encode(),
        properties=pika.BasicProperties(reply_to=cola_respuesta, correlation_id=corr_id),
    )
    for metodo, props, cuerpo in ch.consume(cola_respuesta, auto_ack=True, inactivity_timeout=5):
        if metodo is None:
            print("Sin respuesta: ¿está arrancado servidor_rpc.py?")
            break
        if props.correlation_id == corr_id:
            print("Respuesta:", json.loads(cuerpo))
            break
    ch.cancel()
    conn.close()


if __name__ == "__main__":
    main()
