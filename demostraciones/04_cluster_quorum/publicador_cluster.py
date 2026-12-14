"""Demo 04 - Publicador resistente a la caída de nodos.

Publica mensajes numerados en una quorum queue con publisher confirms. Si el nodo al
que está conectado cae, reconecta a otro y reintenta el MISMO número de secuencia
(por eso puede haber duplicados: entrega "al menos una vez").

Uso:  python demostraciones/04_cluster_quorum/publicador_cluster.py --n 300 --ritmo 0.2
"""
import argparse
import sys
import time
from pathlib import Path

import pika
from pika.exceptions import AMQPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import NODOS_CLUSTER, conectar as conectar_nodo  # noqa: E402  (alias: la función local se llama igual)

COLA = "pedidos.quorum"
ARGS_COLA = {"x-queue-type": "quorum", "x-quorum-initial-group-size": 3}


def conectar():
    """Prueba los nodos por orden hasta que uno responde."""
    while True:
        for host, port in NODOS_CLUSTER:
            try:
                conn = conectar_nodo(host, port)
                ch = conn.channel()
                ch.queue_declare(COLA, durable=True, arguments=ARGS_COLA)
                ch.confirm_delivery()
                print(f"  [conectado al nodo con puerto {port}]", flush=True)
                return conn, ch
            except (AMQPError, OSError):
                continue
        print("  [ningún nodo responde, reintentando...]", flush=True)
        time.sleep(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--ritmo", type=float, default=0.2, help="segundos entre mensajes")
    args = ap.parse_args()

    conn, ch = conectar()
    reintentos = 0
    seq = 1
    while seq <= args.n:
        try:
            ch.basic_publish("", COLA, str(seq).encode(),
                             properties=pika.BasicProperties(delivery_mode=2),
                             mandatory=True)
            if seq % 10 == 0:
                print(f"publicado y confirmado: {seq}", flush=True)
            seq += 1
            time.sleep(args.ritmo)
        except (AMQPError, OSError) as e:
            reintentos += 1
            print(f"  ! fallo en seq={seq} ({type(e).__name__}); reconectando", flush=True)
            conn, ch = conectar()  # se reintenta el mismo seq
    conn.close()
    print(f"Terminado: {args.n} mensajes confirmados, {reintentos} reconexiones.")


if __name__ == "__main__":
    main()
