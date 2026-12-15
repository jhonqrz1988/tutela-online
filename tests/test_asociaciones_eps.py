"""Tests unitarios offline para scripts/extraer_asociaciones_eps.py."""
import csv
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts import extraer_asociaciones_eps as mod


def _crear_xlsx_prueba(filas: list[list[str]]) -> bytes:
    """Construye un archivo .xlsx mínimo válido en memoria con sharedStrings y sheet1."""
    strings: list[str] = []
    idx_map: dict[str, int] = {}

    def idx(s: str) -> int:
        if s not in idx_map:
            idx_map[s] = len(strings)
            strings.append(s)
        return idx_map[s]

    filas_xml = []
    for r_idx, fila in enumerate(filas, start=1):
        celdas_xml = []
        for c_idx, val in enumerate(fila):
            col = chr(ord("A") + c_idx)
            celdas_xml.append(f'<c r="{col}{r_idx}" t="s"><v>{idx(val)}</v></c>')
        filas_xml.append(f'<row r="{r_idx}">{"".join(celdas_xml)}</row>')

    ss_items = "".join(f"<si><t>{s}</t></si>" for s in strings)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(
            "xl/workbook.xml",
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Asociaciones" sheetId="1" r:id="rId1"/></sheets>'
            "</workbook>",
        )
        z.writestr(
            "xl/sharedStrings.xml",
            f'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">{ss_items}</sst>',
        )
        z.writestr(
            "xl/worksheets/sheet1.xml",
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<sheetData>{"".join(filas_xml)}</sheetData>'
            "</worksheet>",
        )
    return buf.getvalue()


class TestNormalizacionEPS(unittest.TestCase):
    def test_normalizar_eps_prioritarias(self):
        casos = {
            "NUEVA EPS S.A.": "Nueva EPS",
            "EPS SANITAS S.A.S.": "EPS Sanitas",
            "EPS Y MEDICINA PREPAGADA SURAMERICANA S.A.": "EPS Sura",
            "SALUD TOTAL EPS-S S.A.": "Salud Total EPS",
            "COOSALUD EPS-S": "Coosalud EPS",
            "EPS FAMISANAR S.A.S.": "Famisanar EPS",
            "COMPENSAR E.P.S.": "Compensar EPS",
            "MUTUAL SER E.S.S.": "Mutual Ser EPS",
        }
        for crudo, esperado in casos.items():
            with self.subTest(crudo=crudo):
                norm = mod.normalizar_eps(crudo)
                self.assertEqual(norm, esperado)
                self.assertTrue(mod.es_eps_prioritaria(norm))

    def test_eps_no_prioritaria_conserva_nombre_y_marca_no(self):
        norm = mod.normalizar_eps("ASMET SALUD EPS")
        self.assertEqual(norm, "ASMET SALUD EPS")
        self.assertFalse(mod.es_eps_prioritaria(norm))


class TestParseadores(unittest.TestCase):
    def test_leer_hoja_xlsx_y_parsear_supersalud(self):
        xlsx = _crear_xlsx_prueba([
            ["DIRECTORIO DE ASOCIACIONES DE USUARIOS"],
            ["EAPB", "DEPARTAMENTO", "MUNICIPIO", "ASOCIACIÓN DE USUARIOS", "CONTACTO", "CORREO ELECTRÓNICO"],
            [
                "NUEVA EPS S.A.",
                "ANTIOQUIA",
                "MEDELLÍN",
                "Asociación Antioquia",
                "Ana Pérez",
                "ana@asociacion.org; segunda@asociacion.org",
            ],
            [
                "ASMET SALUD EPS",
                "CALDAS",
                "AGUADAS",
                "Asociación Aguadas",
                "Luis Gómez",
                "luis@asmetsalud.org",
            ],
        ])
        filas = mod.leer_hoja_xlsx(xlsx, 1)
        registros = mod.parsear_supersalud(filas)
        self.assertEqual(len(registros), 3)
        self.assertEqual(registros[0]["eps"], "Nueva EPS")
        self.assertEqual(registros[0]["es_prioritaria"], "Si")
        self.assertEqual(registros[1]["email"], "segunda@asociacion.org")
        self.assertEqual(registros[2]["eps"], "ASMET SALUD EPS")
        self.assertEqual(registros[2]["es_prioritaria"], "No")

    def test_parsear_coosalud_html_excluye_internos_y_basura(self):
        html_sample = """
        <table>
          <tr><th>Departamento</th><th>Municipio</th><th>Asociación</th><th>Correo</th></tr>
          <tr><td>Bolívar</td><td>Cartagena</td><td>Asousuarios Cartagena</td><td>referente@coosalud.com</td></tr>
          <tr><td>Bolívar</td><td>Turbaco</td><td>Asousuarios Turbaco</td><td>asoturbaco@gmail.com</td></tr>
          <tr><td>Sucre</td><td>Sincelejo</td><td>Asousuarios Sincelejo</td><td>actualizar@asmetsalud.com</td></tr>
        </table>
        """
        registros = mod.parsear_coosalud_html(html_sample)
        limpios = mod.deduplicar_y_enriquecer(registros)
        self.assertEqual([r["email"] for r in limpios], ["asoturbaco@gmail.com"])
        self.assertEqual(limpios[0]["eps"], "Coosalud EPS")
        self.assertEqual(limpios[0]["ciudad"], "Turbaco")


class TestDeduplicacionYExportacion(unittest.TestCase):
    def test_deduplicar_conserva_registro_mas_completo_y_exporta_csv(self):
        filas = [
            {
                "email": "asousuarios@saludtotal.com.co",
                "eps": "Salud Total EPS",
                "nombre_entidad": "Respaldo",
                "contacto": "",
                "ciudad": "Nacional",
                "departamento": "",
                "telefono": "",
                "es_prioritaria": "Si",
                "fuente": "Canal nacional verificado (respaldo)",
            },
            {
                "email": "ASOUSUARIOS@SALUDTOTAL.COM.CO",
                "eps": "Salud Total EPS",
                "nombre_entidad": "Asociación Nacional Salud Total",
                "contacto": "Carlos Ruiz",
                "ciudad": "Bogotá D.C.",
                "departamento": "Bogotá",
                "telefono": "3001234567",
                "es_prioritaria": "Si",
                "fuente": "Supersalud (Directorio Nacional)",
            },
            {
                "email": "roto@gmaiil.com",
                "eps": "Coosalud EPS",
                "nombre_entidad": "Typo",
                "contacto": "",
                "ciudad": "",
                "departamento": "",
                "telefono": "",
                "es_prioritaria": "Si",
                "fuente": "Coosalud",
            },
        ]
        limpios = mod.deduplicar_y_enriquecer(filas)
        self.assertEqual(len(limpios), 1)
        self.assertEqual(limpios[0]["contacto"], "Carlos Ruiz")
        self.assertEqual(limpios[0]["ciudad"], "Bogotá D.C.")

        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "prioritarias.csv"
            n = mod.exportar_csv(ruta, limpios)
            self.assertEqual(n, 1)
            with ruta.open("r", encoding="utf-8-sig", newline="") as f:
                leidas = list(csv.DictReader(f))
            self.assertEqual(leidas[0]["email"], "asousuarios@saludtotal.com.co")
            self.assertEqual(leidas[0]["eps"], "Salud Total EPS")


if __name__ == "__main__":
    unittest.main()
