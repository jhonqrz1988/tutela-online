"""Landing 3D en /: escena, assets, SEO y medición conservados."""
import unittest
from pathlib import Path

from starlette.testclient import TestClient

from app.main import app


class TestLanding3D(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app, raise_server_exceptions=False)

    def test_assets_de_la_escena_existen_y_se_sirven(self):
        for ruta in (
            "/static/landing3d/escena.js",
            "/static/landing3d/three.module.min.js",
            "/static/landing3d/img/logo.webp",
        ):
            with self.subTest(ruta=ruta):
                self.assertTrue(Path("app" + ruta).is_file(), ruta)
                r = self.client.get(ruta)
                self.assertEqual(r.status_code, 200)

    def test_inicio_carga_la_escena_3d(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn('<canvas id="escena"', r.text)
        self.assertIn("import('/static/landing3d/escena.js')", r.text)
        self.assertIn("/static/landing3d/img/logo.webp", r.text)

    def test_conserva_seo_pixeles_y_verificacion(self):
        r = self.client.get("/")
        self.assertIn('<meta property="og:title"', r.text)
        self.assertIn('<link rel="canonical" href="https://tutelapp.co/">', r.text)
        self.assertIn(
            '<meta name="google-site-verification" '
            'content="P3uZYnRQHHlmkXL3Ydkv355cHY_uq2Q4DZk1s3-Lkvo">',
            r.text,
        )
        self.assertIn("fbq('init', '1376039291325899')", r.text)
        self.assertIn("ttq.load('DARUU0RC77U88MSO7QUG')", r.text)
        self.assertIn('"@type": "LegalService"', r.text)
        self.assertIn('"@type": "FAQPage"', r.text)

    def test_conserva_medicion_y_enlaces_del_pie(self):
        r = self.client.get("/")
        self.assertIn("'/api/click-wa'", r.text)
        self.assertIn("'/api/tiktok/track'", r.text)
        self.assertIn("fbq('track', 'Lead'", r.text)
        self.assertIn('href="https://tutelapp.co/como-poner-una-tutela-a-la-eps"', r.text)
        self.assertIn('href="https://tutelapp.co/eps-no-entrega-medicamentos"', r.text)
        self.assertIn('href="https://tutelapp.co/observatorio/"', r.text)
        self.assertIn('href="https://tutelapp.co/privacidad"', r.text)

    def test_escena_importa_three_desde_static(self):
        texto = Path("app/static/landing3d/escena.js").read_text(encoding="utf-8")
        self.assertIn("from '/static/landing3d/three.module.min.js'", texto)


if __name__ == "__main__":
    unittest.main()
