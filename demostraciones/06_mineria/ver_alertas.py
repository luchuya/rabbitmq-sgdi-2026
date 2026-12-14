"""Demo 06 - Escucha TODAS las alertas (patrón '#') con una cola exclusiva y temporal.

Uso:  python demostraciones/06_mineria/ver_alertas.py [--filtro "alerta.*"]
Déjalo abierto en una terminal ANTES de lanzar el detector y el analizador.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import conectar  # noqa: E402
from topologia import declarar  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--filtro", default="#", help="patrón topic, p. ej. 'alerta.*' o 'resena.negativa'")
    args = ap.parse_args()

    conn = conectar()
    ch = conn.channel()
    declarar(ch)
    cola = ch.queue_declare("", exclusive=True).method.queue  # se borra al cerrar la conexión
    ch.queue_bind(cola, "tr.alertas", args.filtro)
    print(f"Escuchando tr.alertas con patrón {args.filtro!r} (Ctrl+C para salir)")

    def al_llegar(_ch, metodo, _props, cuerpo):
        print(f"[{metodo.routing_key}] {cuerpo.decode()}")

    ch.basic_consume(cola, al_llegar, auto_ack=True)
    try:
        ch.start_consuming()
    except KeyboardInterrupt:
        pass
    finally:
        conn.close()


if __name__ == "__main__":
    main()
