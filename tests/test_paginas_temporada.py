"""Páginas estáticas de temporada: /carta/ y /observatorio/.

Son dos HTML autocontenidos (zip entregado por el cliente) servidos desde
``app/static`` con rutas limpias, con y sin slash final. No tocan la landing,
el admin, el webhook ni la BD.
"""
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


class TestPaginasTemporada(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_archivos_en_static(self):
        self.assertTrue(Path("app/static/carta/index.html").is_file())
        self.assertTrue(Path("app/static/observatorio/index.html").is_file())

    def test_carta_con_y_sin_slash(self):
        for path in ("/carta", "/carta/"):
            with self.subTest(path=path):
                r = self.client.get(path)
                self.assertEqual(r.status_code, 200)
                self.assertTrue(r.headers["content-type"].startswith("text/html"))
                self.assertIn("Carta al Niño Dios para mi EPS", r.text)
                self.assertIn("Compartir en mi estado de WhatsApp", r.text)

    def test_observatorio_con_y_sin_slash(self):
        for path in ("/observatorio", "/observatorio/"):
            with self.subTest(path=path):
                r = self.client.get(path)
                self.assertEqual(r.status_code, 200)
                self.assertTrue(r.headers["content-type"].startswith("text/html"))
                self.assertIn("Observatorio de tutelas de salud", r.text)
                self.assertIn("En Colombia se pone una tutela de salud", r.text)

    def test_ruta_inexistente_404(self):
        self.assertEqual(self.client.get("/carta/no-existe").status_code, 404)

    def test_cabeceras_de_seguridad(self):
        r = self.client.get("/carta/")
        self.assertEqual(r.headers.get("x-content-type-options"), "nosniff")
        self.assertEqual(r.headers.get("x-frame-options"), "DENY")
        # La CSP vigente ya permite Google Fonts + imágenes data: de la carta.
        self.assertIn("fonts.googleapis.com", r.headers.get("content-security-policy", ""))
        # Sin cache: el celular debe revalidar y no mostrar una version vieja.
        self.assertIn("no-cache", r.headers.get("cache-control", ""))

    def test_carta_sin_preview_fija_en_movil(self):
        # En movil la preview NO debe quedar fija (sticky tapaba el formulario
        # al desplazar); en escritorio si va fija en su columna.
        r = self.client.get("/carta/")
        self.assertIn("@media(max-width:899px)", r.text)
        self.assertIn(".prev{position:static}", r.text)


if __name__ == "__main__":
    unittest.main()
