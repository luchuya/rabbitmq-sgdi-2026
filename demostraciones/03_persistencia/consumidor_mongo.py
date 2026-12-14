"""Demo 03 - Del broker a una base de datos NoSQL (MongoDB).

Consume 'pedidos.clean' y guarda cada pedido con un upsert por order_id.
El upsert hace el consumidor IDEMPOTENTE: si RabbitMQ reentrega un mensaje
(entrega "al menos una vez"), el documento no se duplica.
El ack se envía DESPUÉS de escribir en MongoDB.

Uso:  python demostraciones/03_persistencia/consumidor_mongo.py [--idle 3] [--mongo mongodb://localhost:27017]
"""
import argparse
import json
import sys
from pathlib import Path

from pymongo import MongoClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import conectar  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--idle", type=float, default=3.0)
    ap.add_argument("--mongo", default="mongodb://localhost:27017")
    args = ap.parse_args()

    coleccion = MongoClient(args.mongo).ticketrush.pedidos
    coleccion.create_index("order_id", unique=True)

    conn = conectar()
    ch = conn.channel()
    ch.queue_declare("pedidos.clean", durable=True)
    ch.basic_qos(prefetch_count=100)

    escritos = 0
    for metodo, _props, cuerpo in ch.consume("pedidos.clean", inactivity_timeout=args.idle):
        if metodo is None:
            break
        pedido = json.loads(cuerpo)
        coleccion.update_one({"order_id": pedido["order_id"]}, {"$set": pedido}, upsert=True)
        ch.basic_ack(metodo.delivery_tag)
        escritos += 1

    ch.cancel()
    conn.close()
    print(f"Procesados {escritos} mensajes. Documentos en MongoDB: {coleccion.count_documents({})}")


if __name__ == "__main__":
    main()
