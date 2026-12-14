"""Demo 06 - Consumidor analítico: análisis de sentimiento de reseñas.

Publica en tr.alertas con la clave 'resena.negativa' o 'resena.positiva'.

Uso:  python demostraciones/06_mineria/analizador_resenas.py [--idle 4]
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import conectar  # noqa: E402
from logica import sentimiento  # noqa: E402
from topologia import declarar  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--idle", type=float, default=4.0)
    args = ap.parse_args()

    conn = conectar()
    ch = conn.channel()
    declarar(ch)
    pub = conn.channel()

    for metodo, _p, cuerpo in ch.consume("q.resenas", inactivity_timeout=args.idle):
        if metodo is None:
            break
        resena = json.loads(cuerpo)
        puntos, etiqueta = sentimiento(resena["texto"])
        if etiqueta != "neutra":
            salida = {"concierto": resena["concierto"], "puntos": puntos, "texto": resena["texto"]}
            # clave: resena.negativa | resena.positiva
            pub.basic_publish("tr.alertas", f"resena.{etiqueta}", json.dumps(salida).encode())
        print(f"[{etiqueta:8}] ({puntos:+d}) {resena['texto']}")
        ch.basic_ack(metodo.delivery_tag)
    ch.cancel()
    conn.close()


if __name__ == "__main__":
    main()
