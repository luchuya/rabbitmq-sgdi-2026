"""Demo 06 - Genera tráfico: compras normales, una ráfaga de un bot y reseñas.

Uso:  python demostraciones/06_mineria/productor_eventos.py [--compras 150] [--bot 40]
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

import pika

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import conectar  # noqa: E402
from topologia import declarar  # noqa: E402

RESENAS = [
    ("rock", "El concierto fue increíble, el sonido perfecto y volvería mañana"),
    ("rock", "Pésimo, había colas enormes y la entrada era carísima, una estafa"),
    ("jazz", "No estuvo bueno, el local sucio y el sonido fatal"),
    ("jazz", "Noche espectacular, lo mejor que he visto, muy recomendable"),
    ("pop", "Estuvo bien, nada más"),
    ("pop", "Decepcionante: concierto cancelado a última hora"),
    ("indie", "Genial, brutal el directo, inolvidable"),
]
CIUDADES = ["madrid", "barcelona", "sevilla", "valencia", "bilbao"]


def publicar(ch, clave, cuerpo):
    ch.basic_publish("tr.eventos", clave, json.dumps(cuerpo).encode(),
                     properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--compras", type=int, default=150, help="compras de usuarios normales")
    ap.add_argument("--bot", type=int, default=40, help="compras del bot (misma IP)")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    rng = random.Random(args.seed)

    conn = conectar()
    ch = conn.channel()
    declarar(ch)
    ch.confirm_delivery()

    ahora = time.time()
    # Compras normales: IPs distintas, repartidas en el tiempo
    for i in range(args.compras):
        ip = f"85.{rng.randint(1, 250)}.{rng.randint(1, 250)}.{rng.randint(1, 250)}"
        publicar(ch, f"compra.{rng.choice(CIUDADES)}",
                 {"order_id": f"N-{i}", "ip": ip, "ts": ahora + i * 0.5})
    # Bot de reventa: la misma IP compra muy rápido
    for i in range(args.bot):
        publicar(ch, "compra.madrid",
                 {"order_id": f"BOT-{i}", "ip": "203.0.113.77", "ts": ahora + 10 + i * 0.3})
    for concierto, texto in RESENAS:
        publicar(ch, f"resena.{concierto}", {"concierto": concierto, "texto": texto})
    conn.close()
    print(f"Publicadas {args.compras + args.bot} compras ({args.bot} del bot) y {len(RESENAS)} reseñas.")


if __name__ == "__main__":
    main()
