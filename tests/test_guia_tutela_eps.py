"""Guía SEO /como-poner-una-tutela-a-la-eps: ruta, píxeles y enlaces del pie."""
import unittest

from starlette.testclient import TestClient

from app.main import app

GUIA = "/como-poner-una-tutela-a-la-eps"


class TestGuiaTutelaEps(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app, raise_server_exceptions=False)

    def test_pagina_publicada_con_titulo_y_canonical(self):
        r = self.client.get(GUIA)
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/html", r.headers["content-type"])
        self.assertIn("Cómo poner una tutela a la EPS por internet", r.text)
        self.assertIn(
            '<link rel="canonical" href="https://tutelapp.co/como-poner-una-tutela-a-la-eps">',
            r.text,
        )

    def test_mismos_pixeles_del_inicio(self):
        r = self.client.get(GUIA)
        self.assertIn("fbq('init', '1376039291325899')", r.text)
        self.assertIn("fbq('track', 'PageView')", r.text)
        self.assertIn("ttq.load('DARUU0RC77U88MSO7QUG')", r.text)
        self.assertIn("ttq.page()", r.text)
        # Sin el comentario marcador del archivo entregado.
        self.assertNotIn("Desarrollador: pegar aquí", r.text)

    def test_pie_landing_enlaza_guia_y_observatorio(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(
            f'href="{GUIA}"' in r.text
            or f'href="https://tutelapp.co{GUIA}"' in r.text,
            "falta enlace a la guía en el pie",
        )
        self.assertTrue(
            'href="/observatorio/"' in r.text
            or 'href="https://tutelapp.co/observatorio/"' in r.text,
            "falta enlace al observatorio en el pie",
        )


if __name__ == "__main__":
    unittest.main()
