"""Demo 06 - Consumidor analítico: detecta ráfagas de compras por IP y publica alertas.

Uso:  python demostraciones/06_mineria/detector_fraude.py [--umbral 20] [--ventana 60] [--idle 4]
"""
import argparse
import json
import sys
from pathlib import Path

import pika

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import conectar  # noqa: E402
from logica import DetectorRafaga  # noqa: E402
from topologia import declarar  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--umbral", type=int, default=20)
    ap.add_argument("--ventana", type=float, default=60.0)
    ap.add_argument("--idle", type=float, default=4.0)
    args = ap.parse_args()

    conn = conectar()
    ch = conn.channel()
    declarar(ch)
    ch.basic_qos(prefetch_count=100)
    pub = conn.channel()

    detector = DetectorRafaga(args.umbral, args.ventana)
    vistos = alertas = 0
    for metodo, _p, cuerpo in ch.consume("q.fraude", inactivity_timeout=args.idle):
        if metodo is None:
            break
        evento = json.loads(cuerpo)
        vistos += 1
        alerta = detector.procesar(evento["ip"], evento["ts"])
        if alerta:
            alertas += 1
            pub.basic_publish("tr.alertas", "alerta.fraude", json.dumps(alerta).encode())
            print("ALERTA ->", alerta)
        ch.basic_ack(metodo.delivery_tag)
    ch.cancel()
    conn.close()
    print(f"Analizadas {vistos} compras, {alertas} alertas.")


if __name__ == "__main__":
    main()
