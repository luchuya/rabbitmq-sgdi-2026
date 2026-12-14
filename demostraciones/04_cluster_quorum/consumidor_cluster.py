"""Demo 04 - Consumidor que audita la integridad: huecos y duplicados.

Lee los números de secuencia de la quorum queue y, al terminar, informa de:
  - huecos     -> mensajes perdidos (NO deberían existir con quorum queue + confirms)
  - duplicados -> mensajes reentregados (esperables: at-least-once)

Uso:  python demostraciones/04_cluster_quorum/consumidor_cluster.py --esperados 300 --idle 15
"""
import argparse
import sys
import time
from pathlib import Path

from pika.exceptions import AMQPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import NODOS_CLUSTER, conectar as conectar_nodo  # noqa: E402  (alias: la función local se llama igual)

COLA = "pedidos.quorum"
ARGS_COLA = {"x-queue-type": "quorum", "x-quorum-initial-group-size": 3}


def conectar():
    while True:
        for host, port in NODOS_CLUSTER:
            try:
                conn = conectar_nodo(host, port)
                ch = conn.channel()
                ch.queue_declare(COLA, durable=True, arguments=ARGS_COLA)
                ch.basic_qos(prefetch_count=20)
                print(f"  [consumiendo desde el nodo con puerto {port}]", flush=True)
                return conn, ch
            except (AMQPError, OSError):
                continue
        time.sleep(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--esperados", type=int, default=300)
    ap.add_argument("--idle", type=float, default=15.0, help="segundos sin mensajes para terminar")
    args = ap.parse_args()

    vistos = set()
    total = duplicados = 0
    conn, ch = conectar()
    while len(vistos) < args.esperados:
        try:
            for metodo, _p, cuerpo in ch.consume(COLA, inactivity_timeout=args.idle):
                if metodo is None:
                    raise TimeoutError
                seq = int(cuerpo)
                total += 1
                if seq in vistos:
                    duplicados += 1
                vistos.add(seq)
                ch.basic_ack(metodo.delivery_tag)
                if len(vistos) >= args.esperados:
                    break
        except TimeoutError:
            break
        except (AMQPError, OSError) as e:
            print(f"  ! conexión perdida ({type(e).__name__}); reconectando", flush=True)
            conn, ch = conectar()

    huecos = sorted(set(range(1, args.esperados + 1)) - vistos)
    print(f"\nRecibidos: {total} | únicos: {len(vistos)} | duplicados: {duplicados}")
    print(f"Huecos (perdidos): {len(huecos)} {huecos[:20]}")
    print("RESULTADO:", "SIN PÉRDIDAS" if not huecos else "HAY PÉRDIDAS")


if __name__ == "__main__":
    main()
