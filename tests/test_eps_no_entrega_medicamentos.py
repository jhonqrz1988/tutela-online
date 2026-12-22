"""Página /eps-no-entrega-medicamentos: ruta, slash 301, píxeles y pie."""
import unittest

from starlette.testclient import TestClient

from app.main import app

RUTA = "/eps-no-entrega-medicamentos"


class TestEpsNoEntregaMedicamentos(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app, raise_server_exceptions=False)

    def test_pagina_publicada_sin_slash(self):
        r = self.client.get(RUTA)
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/html", r.headers["content-type"])
        self.assertIn("¿La EPS no te entrega el medicamento?", r.text)
        self.assertIn(
            '<link rel="canonical" href="https://tutelapp.co/eps-no-entrega-medicamentos">',
            r.text,
        )

    def test_slash_final_redirige_301_a_sin_slash(self):
        r = self.client.get(RUTA + "/", follow_redirects=False)
        self.assertEqual(r.status_code, 301)
        location = r.headers.get("location", "")
        self.assertTrue(location.endswith(RUTA), location)
        self.assertFalse(location.endswith(RUTA + "/"), location)

    def test_pixeles_ya_puestos_una_sola_vez(self):
        r = self.client.get(RUTA)
        self.assertEqual(r.text.count("fbq('init', '1376039291325899')"), 1)
        self.assertEqual(r.text.count("ttq.load('DARUU0RC77U88MSO7QUG')"), 1)

    def test_pie_landing_enlaza_la_pagina(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(
            f'href="{RUTA}"' in r.text
            or f'href="https://tutelapp.co{RUTA}"' in r.text,
            "falta enlace a la página en el pie",
        )
        self.assertIn("La EPS no entrega medicamentos", r.text)


if __name__ == "__main__":
    unittest.main()
