"""Demo 02 - Muestra cuántos mensajes hay en cada cola y, opcionalmente, inspecciona la DLQ.

Uso:  python demostraciones/02_ingesta_validacion/estado_colas.py [--dlq 5]
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import conectar  # noqa: E402
from topologia import declarar  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dlq", type=int, default=0, help="nº de mensajes de la DLQ a mostrar")
    args = ap.parse_args()

    conn = conectar()
    ch = conn.channel()
    declarar(ch)
    for cola in ("pedidos.raw", "pedidos.clean", "pedidos.dlq"):
        n = ch.queue_declare(cola, passive=True).method.message_count
        print(f"{cola:<15} {n:>6} mensajes")

    if args.dlq:
        print(f"\nPrimeros {args.dlq} mensajes de la DLQ (se devuelven a la cola, no se consumen):")
        vistos = []
        for _ in range(args.dlq):
            metodo, props, cuerpo = ch.basic_get("pedidos.dlq", auto_ack=False)
            if metodo is None:
                break
            vistos.append(metodo.delivery_tag)
            muerte = (props.headers or {}).get("x-death", [{}])[0]
            print(f"- motivo={muerte.get('reason')} cola_origen={muerte.get('queue')}")
            print(f"  cuerpo={cuerpo[:110]!r}")
        for tag in vistos:
            ch.basic_nack(tag, requeue=True)
    conn.close()


if __name__ == "__main__":
    main()
