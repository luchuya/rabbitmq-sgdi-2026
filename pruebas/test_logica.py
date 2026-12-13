"""Tests unitarios de la lógica pura (no necesitan RabbitMQ ni pika).

Ejecutar desde la raíz del repo:   python -m unittest discover -s pruebas -v
"""
import json
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "demostraciones" / "02_ingesta_validacion"))
sys.path.insert(0, str(RAIZ / "demostraciones" / "06_mineria"))

from logica import DetectorRafaga, prob_agotado, sentimiento  # noqa: E402
from validacion import Deduplicador, PedidoInvalido, normalizar, parsear  # noqa: E402

BUENO = {"order_id": "TR-1", "cliente": " a@b.test ", "concierto": "Rock", "ciudad": " madrid ",
         "entradas": "2", "precio_unit": "39.9", "fecha": "21/12/2026"}


class TestValidacion(unittest.TestCase):
    def test_normaliza_pedido_correcto(self):
        p = normalizar(parsear(json.dumps(BUENO).encode()))
        self.assertEqual(p["ciudad"], "Madrid")
        self.assertEqual(p["concierto"], "rock")
        self.assertEqual(p["fecha"], "2026-12-21")
        self.assertEqual(p["total"], 79.8)

    def test_json_roto(self):
        with self.assertRaises(PedidoInvalido):
            parsear(json.dumps(BUENO).encode()[:-5])

    def test_falta_campo(self):
        malo = dict(BUENO)
        malo.pop("ciudad")
        with self.assertRaises(PedidoInvalido):
            parsear(json.dumps(malo).encode())

    def test_precio_negativo_entradas_texto_y_fecha_mala(self):
        for cambio in ({"precio_unit": -5}, {"entradas": "muchas"}, {"entradas": 99},
                       {"fecha": "mañana por la tarde"}):
            with self.assertRaises(PedidoInvalido, msg=str(cambio)):
                normalizar({**BUENO, **cambio})

    def test_deduplicador(self):
        d = Deduplicador(capacidad=2)
        self.assertFalse(d.es_repetido("a"))
        self.assertTrue(d.es_repetido("a"))
        d.es_repetido("b")
        d.es_repetido("c")  # expulsa 'a' (capacidad 2)
        self.assertFalse(d.es_repetido("a"))


class TestFraude(unittest.TestCase):
    def test_rafaga_dispara_una_sola_alerta(self):
        det = DetectorRafaga(umbral=20, ventana=60)
        alertas = [det.procesar("1.1.1.1", i * 0.3) for i in range(40)]
        self.assertEqual(sum(a is not None for a in alertas), 1)

    def test_trafico_normal_no_alerta(self):
        det = DetectorRafaga(umbral=20, ventana=60)
        self.assertTrue(all(det.procesar("2.2.2.2", i * 10.0) is None for i in range(50)))

    def test_ips_distintas_no_se_mezclan(self):
        det = DetectorRafaga(umbral=5, ventana=60)
        self.assertTrue(all(det.procesar(f"ip{i}", i) is None for i in range(100)))


class TestSentimiento(unittest.TestCase):
    def test_etiquetas(self):
        self.assertEqual(sentimiento("El concierto fue increíble y perfecto")[1], "positiva")
        self.assertEqual(sentimiento("Pésimo, una estafa")[1], "negativa")
        self.assertEqual(sentimiento("Estuvo bien, nada más")[1], "neutra")

    def test_negacion(self):
        self.assertEqual(sentimiento("No estuvo bueno")[1], "negativa")


class TestModeloJuguete(unittest.TestCase):
    def test_mas_demanda_mas_probabilidad(self):
        self.assertGreater(prob_agotado(2000, 50, 40), prob_agotado(100, 500, 40))
        self.assertTrue(0 < prob_agotado(900, 120, 55) < 1)


if __name__ == "__main__":
    unittest.main()
