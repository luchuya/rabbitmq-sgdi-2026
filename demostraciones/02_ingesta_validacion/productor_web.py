"""Demo 02 - Simula la web de TicketRush enviando pedidos (algunos corruptos o repetidos).

Uso:  python demostraciones/02_ingesta_validacion/productor_web.py --n 300 --malos 0.15 --repetidos 0.05
"""
import argparse
import json
import random
import sys
from pathlib import Path

import pika

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import conectar  # noqa: E402
from topologia import declarar  # noqa: E402

CONCIERTOS = ["rock", "jazz", "pop", "indie", "reggaeton"]
CIUDADES = ["Madrid", "Barcelona", "Sevilla", "Valencia", "Bilbao", "Lima"]


def pedido_valido(i: int, rng: random.Random) -> dict:
    return {
        "order_id": f"TR-{i:06d}",
        "cliente": f"cliente{rng.randint(1, 5000)}@correo.test",
        "concierto": rng.choice(CONCIERTOS),
        "ciudad": rng.choice(CIUDADES),
        "entradas": rng.randint(1, 4),
        "precio_unit": rng.choice([25.0, 39.9, 55.0, 80.0]),
        "fecha": rng.choice(["2026-12-20", "21/12/2026", "22-12-2026"]),
    }


def estropear(p: dict, rng: random.Random) -> bytes:
    """Devuelve un cuerpo defectuoso de uno de cinco tipos."""
    tipo = rng.choice(["json_roto", "falta_campo", "precio_negativo", "entradas_texto", "fecha_mala"])
    if tipo == "json_roto":
        return json.dumps(p).encode()[:-7]
    if tipo == "falta_campo":
        p.pop(rng.choice(["ciudad", "precio_unit", "fecha"]))
    elif tipo == "precio_negativo":
        p["precio_unit"] = -abs(p["precio_unit"])
    elif tipo == "entradas_texto":
        p["entradas"] = "muchas"
    else:
        p["fecha"] = "mañana por la tarde"
    return json.dumps(p).encode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300, help="pedidos a generar")
    ap.add_argument("--malos", type=float, default=0.15, help="fracción de pedidos corruptos")
    ap.add_argument("--repetidos", type=float, default=0.05, help="fracción reenviada (duplicados)")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    rng = random.Random(args.seed)

    conn = conectar()
    ch = conn.channel()
    declarar(ch)
    ch.confirm_delivery()  # publisher confirms: el broker confirma cada mensaje

    enviados = malos = repes = 0
    for i in range(1, args.n + 1):
        p = pedido_valido(i, rng)
        if rng.random() < args.malos:
            cuerpo = estropear(p, rng)
            malos += 1
        else:
            cuerpo = json.dumps(p).encode()
        copias = 2 if rng.random() < args.repetidos else 1
        repes += copias - 1
        for _ in range(copias):
            ch.basic_publish(
                "tr.ingesta", "pedido.nuevo", cuerpo,
                properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"),
            )
            enviados += 1
    conn.close()
    print(f"Enviados {enviados} mensajes ({malos} corruptos, {repes} duplicados exactos).")


if __name__ == "__main__":
    main()
