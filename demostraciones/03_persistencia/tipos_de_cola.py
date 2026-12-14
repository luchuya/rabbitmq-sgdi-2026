"""Demo 03 - Classic vs Quorum vs Stream.

Declara una cola de cada tipo, publica 5 mensajes en cada una y lee dos veces:
  - classic / quorum: la lectura es DESTRUCTIVA (tras el ack el mensaje desaparece)
  - stream:           es un log de solo-añadir; se puede releer desde el principio

Uso:  python demostraciones/03_persistencia/tipos_de_cola.py
"""
import sys
from pathlib import Path

import pika

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import conectar  # noqa: E402

TIPOS = {"classic": "demo.classic", "quorum": "demo.quorum", "stream": "demo.stream"}


def declarar(ch):
    for tipo, nombre in TIPOS.items():
        ch.queue_delete(nombre)
        ch.queue_declare(nombre, durable=True, arguments={"x-queue-type": tipo})


def publicar(ch):
    ch.confirm_delivery()
    for nombre in TIPOS.values():
        for i in range(1, 6):
            ch.basic_publish("", nombre, f"evento {i}".encode(),
                             properties=pika.BasicProperties(delivery_mode=2))


def leer_destructivo(ch, nombre):
    cuerpos = []
    while True:
        metodo, _, cuerpo = ch.basic_get(nombre, auto_ack=True)
        if metodo is None:
            return cuerpos
        cuerpos.append(cuerpo.decode())


def leer_stream(conn, desde):
    """Un stream exige prefetch y ack manual; 'x-stream-offset' elige desde dónde leer."""
    ch = conn.channel()
    ch.basic_qos(prefetch_count=10)
    cuerpos = []
    for metodo, _, cuerpo in ch.consume("demo.stream", arguments={"x-stream-offset": desde},
                                        inactivity_timeout=1.5):
        if metodo is None:
            break
        cuerpos.append(cuerpo.decode())
        ch.basic_ack(metodo.delivery_tag)
    ch.cancel()
    ch.close()
    return cuerpos


def main():
    conn = conectar()
    ch = conn.channel()
    declarar(ch)
    publicar(ch)

    for tipo in ("classic", "quorum"):
        nombre = TIPOS[tipo]
        print(f"{tipo:8} 1ª lectura: {leer_destructivo(ch, nombre)}")
        print(f"{tipo:8} 2ª lectura: {leer_destructivo(ch, nombre)}   <- vacía, el mensaje se consumió")

    print(f"stream   1ª lectura: {leer_stream(conn, 'first')}")
    print(f"stream   2ª lectura: {leer_stream(conn, 'first')}   <- sigue ahí: es un log")
    print(f"stream   solo nuevos ('next'): {leer_stream(conn, 'next')}")
    conn.close()


if __name__ == "__main__":
    main()
