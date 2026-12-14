"""Demo 06 - Patrón RPC (servidor): un 'modelo' que responde predicciones por RabbitMQ.

El cliente envía la petición con reply_to (cola de respuesta) y correlation_id (para
emparejar la respuesta con su petición). Ver cliente_rpc.py.

Uso:  python demostraciones/06_mineria/servidor_rpc.py
"""
import json
import sys
from pathlib import Path

import pika

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import conectar  # noqa: E402
from logica import prob_agotado  # noqa: E402


def main():
    conn = conectar()
    ch = conn.channel()
    ch.queue_declare("rpc.prediccion", durable=True)  # RabbitMQ 4.x: sin colas transitorias no exclusivas
    ch.basic_qos(prefetch_count=1)

    def atender(canal, metodo, props, cuerpo):
        peticion = json.loads(cuerpo)
        respuesta = {"prob_agotado": prob_agotado(
            peticion["demanda_ultima_hora"], peticion["entradas_restantes"], peticion["precio"])}
        canal.basic_publish("", props.reply_to, json.dumps(respuesta).encode(),
                            properties=pika.BasicProperties(correlation_id=props.correlation_id))
        canal.basic_ack(metodo.delivery_tag)

    ch.basic_consume("rpc.prediccion", atender)
    print("Servidor RPC listo (Ctrl+C para salir)")
    try:
        ch.start_consuming()
    except KeyboardInterrupt:
        pass
    finally:
        conn.close()


if __name__ == "__main__":
    main()
