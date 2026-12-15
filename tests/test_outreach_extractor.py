"""Tests unitarios offline para scripts/extraer_directorio_outreach.py."""
import csv
import tempfile
import unittest
from pathlib import Path

from scripts import extraer_directorio_outreach as ext


class TestLimpiezaYEmails(unittest.TestCase):
    def test_extraer_emails_multiples_y_normalizados(self):
        celda = "Contacto: PERSONERIA@Municipio.GOV.CO; aux@municipio.gov.co. / invalido@"
        self.assertEqual(
            ext.extraer_emails(celda),
            ["personeria@municipio.gov.co", "aux@municipio.gov.co"],
        )

    def test_limpiar_texto_descarta_no_provisto(self):
        self.assertEqual(ext.limpiar_texto("No Provisto"), "")
        self.assertEqual(ext.limpiar_texto("  N/A  "), "")
        self.assertEqual(ext.limpiar_texto("  Villavicencio   Meta "), "Villavicencio Meta")

    def test_es_correo_gratuito(self):
        self.assertTrue(ext.es_correo_gratuito("alguien@gmail.com"))
        self.assertTrue(ext.es_correo_gratuito("abogado@HOTMAIL.COM"))
        self.assertFalse(ext.es_correo_gratuito("contacto@personeriademanizales.gov.co"))
        self.assertFalse(ext.es_correo_gratuito("juridico@uniandes.edu.co"))


class TestNormalizacionSegmentos(unittest.TestCase):
    def test_normalizar_personeria_filtra_por_nombre_y_limpia(self):
        raw = {
            "nombre_entidad": "PERSONERIA MUNICIPAL DE MANIZALES",
            "correo_electronico": "Contacto@PersoneriaDeManizales.gov.co",
            "nombre_representante_legal": "No Provisto",
            "ciudad": "Manizales",
            "departamento": "Caldas",
            "numero_fax": "6068800000",
        }
        filas = ext.normalizar_fila("personerias", raw)
        self.assertEqual(len(filas), 1)
        self.assertEqual(filas[0]["email"], "contacto@personeriademanizales.gov.co")
        self.assertEqual(filas[0]["contacto"], "")
        self.assertEqual(filas[0]["ciudad"], "Manizales")

        # Si el nombre no contiene PERSONER, se descarta.
        ajeno = {**raw, "nombre_entidad": "ALCALDIA MUNICIPAL DE MANIZALES"}
        self.assertEqual(ext.normalizar_fila("personerias", ajeno), [])

    def test_normalizar_consultorios(self):
        raw = {
            "universidad": "Universidad Nacional",
            "director_consultorio_jur": "Dra. Laura Gómez",
            "ciudad": "Bogotá",
            "departamento": "Bogotá D.C.",
            "telefono_celular": "3001234567",
            "correo_electronico_dir": "consultorio@unal.edu.co",
        }
        filas = ext.normalizar_fila("consultorios", raw)
        self.assertEqual(len(filas), 1)
        self.assertEqual(filas[0]["email"], "consultorio@unal.edu.co")
        self.assertEqual(filas[0]["nombre_entidad"], "Universidad Nacional")

    def test_normalizar_conciliacion(self):
        raw = {
            "nombre": "Centro de Conciliación Cámara de Comercio",
            "clase_centro": "Entidad sin ánimo de lucro",
            "ciudad": "Medellín",
            "departamento": "Antioquia",
            "tel_fono_centro": "6044449758",
            "correo_centro": "conciliacion@camaramedellin.com.co",
        }
        filas = ext.normalizar_fila("conciliacion", raw)
        self.assertEqual(len(filas), 1)
        self.assertEqual(filas[0]["email"], "conciliacion@camaramedellin.com.co")

    def test_normalizar_secretarias_salud_dos_correos(self):
        raw = {
            "nomentidad": "Secretaría de Salud de Antioquia",
            "nomubicacion": "Medellín",
            "depto": "Antioquia",
            "nomemail_1": "salud1@antioquia.gov.co",
            "nomemail_2": "salud2@antioquia.gov.co",
        }
        filas = ext.normalizar_fila("secretarias_salud", raw)
        self.assertEqual(
            [f["email"] for f in filas],
            ["salud1@antioquia.gov.co", "salud2@antioquia.gov.co"],
        )


class TestDeduplicacionYExportacion(unittest.TestCase):
    def test_deduplicar_y_filtrar_institucionales(self):
        filas = [
            {"email": "A@entidad.gov.co", "nombre_entidad": "Entidad 1"},
            {"email": "a@entidad.gov.co", "nombre_entidad": "Entidad 1 duplicada"},
            {"email": "personal@gmail.com", "nombre_entidad": "Entidad Gmail"},
        ]
        todos = ext.deduplicar_contactos(filas, solo_institucionales=False)
        self.assertEqual([f["email"] for f in todos], ["a@entidad.gov.co", "personal@gmail.com"])

        inst = ext.deduplicar_contactos(filas, solo_institucionales=True)
        self.assertEqual([f["email"] for f in inst], ["a@entidad.gov.co"])

    def test_exportar_csv_utf8_sig(self):
        filas = [
            {
                "email": "contacto@personeria.gov.co",
                "nombre_entidad": "Personería de Bogotá",
                "contacto": "Juan Pérez",
                "ciudad": "Bogotá",
                "departamento": "Bogotá D.C.",
                "telefono": "6013820450",
                "segmento": "personerias",
                "fuente": "datos.gov.co",
            }
        ]
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "personerias.csv"
            n = ext.exportar_csv(ruta, filas)
            self.assertEqual(n, 1)
            with ruta.open("r", encoding="utf-8-sig", newline="") as f:
                leidas = list(csv.DictReader(f))
            self.assertEqual(len(leidas), 1)
            self.assertEqual(leidas[0]["nombre_entidad"], "Personería de Bogotá")


if __name__ == "__main__":
    unittest.main()
