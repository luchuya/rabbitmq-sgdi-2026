"""Demo 01 - Los 4 tipos de exchange con el caso TicketRush.

Declara un exchange de cada tipo (direct, fanout, topic, headers), enlaza colas,
publica mensajes de prueba y muestra en qué cola ha caído cada uno.

Uso:  python demostraciones/01_intercambios/demo_intercambios.py
"""
import json
import sys
from pathlib import Path

import pika
from pika.exceptions import UnroutableError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import conectar  # noqa: E402

COLAS = ["q.pagos", "q.errores", "q.email", "q.push", "q.analytics",
         "q.madrid", "q.todos", "q.rock", "q.vip", "q.app"]
EXCHANGES = ["tr.direct", "tr.fanout", "tr.topic", "tr.headers"]


def preparar(ch):
    for ex in EXCHANGES:
        ch.exchange_delete(ex)
    for q in COLAS:
        ch.queue_delete(q)
        ch.queue_declare(q, durable=True)  # RabbitMQ 4.x ya no permite colas transitorias no exclusivas

    # DIRECT: coincidencia exacta de la routing key
    ch.exchange_declare("tr.direct", "direct")
    ch.queue_bind("q.pagos", "tr.direct", "pago.ok")
    ch.queue_bind("q.errores", "tr.direct", "pago.error")

    # FANOUT: copia a todas las colas enlazadas (la routing key se ignora)
    ch.exchange_declare("tr.fanout", "fanout")
    for q in ("q.email", "q.push", "q.analytics"):
        ch.queue_bind(q, "tr.fanout")

    # TOPIC: patrones. '*' = una palabra, '#' = cero o más palabras
    ch.exchange_declare("tr.topic", "topic")
    ch.queue_bind("q.madrid", "tr.topic", "pedido.*.madrid")
    ch.queue_bind("q.todos", "tr.topic", "pedido.#")
    ch.queue_bind("q.rock", "tr.topic", "pedido.rock.*")

    # HEADERS: enruta por atributos (x-match = all | any)
    ch.exchange_declare("tr.headers", "headers")
    ch.queue_bind("q.vip", "tr.headers",
                  arguments={"x-match": "all", "tipo": "vip", "pais": "ES"})
    ch.queue_bind("q.app", "tr.headers",
                  arguments={"x-match": "any", "canal": "app", "prioridad": "alta"})


def publicar(ch, exchange, clave, texto, headers=None):
    props = pika.BasicProperties(headers=headers, delivery_mode=1)
    try:
        ch.basic_publish(exchange, clave, json.dumps({"msg": texto}).encode(),
                         properties=props, mandatory=True)
        destino = ""
    except UnroutableError:
        destino = "  -> SIN RUTA (el mensaje se devuelve al productor)"
    print(f"  [{exchange:10}] key={clave or '-':<24} {texto}{destino}")


def vaciar(ch):
    print("\nContenido de cada cola tras publicar:")
    for q in COLAS:
        cuerpos = []
        while True:
            metodo, _, cuerpo = ch.basic_get(q, auto_ack=True)
            if metodo is None:
                break
            cuerpos.append(json.loads(cuerpo)["msg"])
        print(f"  {q:<12} ({len(cuerpos)}) {cuerpos}")


def main():
    conn = conectar()
    ch = conn.channel()
    ch.confirm_delivery()  # necesario para detectar mensajes no enrutables con mandatory
    preparar(ch)

    print("DIRECT - la clave debe coincidir exactamente")
    publicar(ch, "tr.direct", "pago.ok", "pago #1 correcto")
    publicar(ch, "tr.direct", "pago.error", "pago #2 rechazado por el banco")
    publicar(ch, "tr.direct", "pago.otro", "clave que nadie escucha")

    print("\nFANOUT - uno entra, todos reciben copia")
    publicar(ch, "tr.fanout", "", "entradas agotadas para el concierto de rock")

    print("\nTOPIC - patrones sobre la routing key")
    publicar(ch, "tr.topic", "pedido.rock.madrid", "pedido de rock en Madrid")
    publicar(ch, "tr.topic", "pedido.jazz.madrid", "pedido de jazz en Madrid")
    publicar(ch, "tr.topic", "pedido.rock.sevilla", "pedido de rock en Sevilla")
    publicar(ch, "tr.topic", "pedido.pop.barcelona", "pedido de pop en Barcelona")

    print("\nHEADERS - enrutado por atributos")
    publicar(ch, "tr.headers", "", "cliente VIP de España", {"tipo": "vip", "pais": "ES"})
    publicar(ch, "tr.headers", "", "compra desde la app", {"canal": "app"})
    publicar(ch, "tr.headers", "", "VIP de Perú (solo cumple 'tipo')", {"tipo": "vip", "pais": "PE"})

    vaciar(ch)
    conn.close()


if __name__ == "__main__":
    main()
