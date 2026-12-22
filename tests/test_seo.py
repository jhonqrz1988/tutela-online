import unittest

from starlette.testclient import TestClient

from app.config import settings
from app.main import app


class TestSEO(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app, raise_server_exceptions=False)
        self.base = settings.app_url.rstrip("/")

    def test_robots_txt_permite_indice_y_bloquea_admin(self):
        r = self.client.get("/robots.txt")
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/plain", r.headers["content-type"])
        self.assertIn("Disallow: /admin", r.text)
        self.assertIn(f"Sitemap: {self.base}/sitemap.xml", r.text)

    def test_sitemap_xml_lista_paginas_publicas(self):
        r = self.client.get("/sitemap.xml")
        self.assertEqual(r.status_code, 200)
        self.assertIn("<urlset", r.text)
        self.assertIn(f"<loc>{self.base}/</loc>", r.text)
        self.assertIn(f"<loc>{self.base}/privacidad</loc>", r.text)
        self.assertIn(f"<loc>{self.base}/como-poner-una-tutela-a-la-eps</loc>", r.text)
        self.assertIn(f"<loc>{self.base}/eps-no-entrega-medicamentos</loc>", r.text)
        self.assertIn(f"<loc>{self.base}/observatorio/</loc>", r.text)

    def test_landing_open_graph_y_twitter(self):
        r = self.client.get("/")
        self.assertIn('<meta property="og:title"', r.text)
        self.assertIn('property="og:image"', r.text)
        self.assertIn('name="twitter:card"', r.text)
        self.assertIn('<link rel="canonical"', r.text)

    def test_landing_json_ld_legal_service_y_faq(self):
        r = self.client.get("/")
        self.assertIn("application/ld+json", r.text)
        self.assertIn('"@type": "LegalService"', r.text)
        self.assertIn('"@type": "FAQPage"', r.text)

    def test_meta_google_site_verification_en_inicio(self):
        # Fija: no borrar (verificación de Google Search Console del inicio).
        r = self.client.get("/")
        self.assertIn(
            '<meta name="google-site-verification" '
            'content="P3uZYnRQHHlmkXL3Ydkv355cHY_uq2Q4DZk1s3-Lkvo">',
            r.text,
        )

    def test_google_site_verification(self):
        r = self.client.get("/google06550146ee012678.html")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(
            r.text.strip(),
            "google-site-verification: google06550146ee012678.html",
        )


if __name__ == "__main__":
    unittest.main()