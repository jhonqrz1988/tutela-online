"""Extractor consolidado de Asociaciones de Usuarios de EPS en Colombia.

Descarga, parsea, normaliza y deduplica directorios públicos oficiales:
1. Supersalud — Directorio Nacional de Asociaciones de Usuarios (.xlsx)
2. Coosalud — Directorio ASODEUS (HTML)
3. Mutualser — Directorio Alianzas de Usuarios (.xlsx)
4. EPS Sanitas — Integrantes Asociación de Usuarios 2025 (.pdf)
5. Canales nacionales verificados de respaldo (Nueva EPS, Sura, Salud Total,
   Famisanar, Compensar, Sanitas)

Genera dos CSV listos para Brevo/Resend en ``storage/outreach/``:
- ``asociaciones_eps_prioritarias.csv`` (8 EPS prioritarias)
- ``asociaciones_eps_todas.csv`` (todas las EAPB del país)
"""
from __future__ import annotations

import argparse
import csv
import html
import io
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path

import fitz
import httpx

# Permite ejecutar tanto `python scripts/extraer_asociaciones_eps.py` como importar `scripts.*`.
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from scripts.extraer_directorio_outreach import extraer_emails, limpiar_texto  # noqa: E402

URL_SUPERSALUD = (
    "https://docs.supersalud.gov.co/PortalWeb/ProteccionUsuario/"
    "OtrosDocumentosProteccionUsuario/directorio-de-asociaciones-de-usuarios.xlsx"
)
URL_COOSALUD = "https://coosalud.com/asodeus/"
URL_MUTUALSER = (
    "https://www.mutualser.com/wp-content/uploads/2026/01/"
    "DIRECTORIO-Alianzas-Usuarios.xlsx"
)
URL_SANITAS_PDF = (
    "https://www.epssanitas.com/usuarios/documents/9441058/550013866/"
    "Integrantes_Asociacion-de-usuarios-sanitas-2025.pdf"
)

CAMPOS_CSV = [
    "email",
    "eps",
    "nombre_entidad",
    "contacto",
    "ciudad",
    "departamento",
    "telefono",
    "es_prioritaria",
    "fuente",
]

EPS_PRIORITARIAS = frozenset({
    "Nueva EPS",
    "EPS Sanitas",
    "EPS Sura",
    "Salud Total EPS",
    "Coosalud EPS",
    "Famisanar EPS",
    "Compensar EPS",
    "Mutual Ser EPS",
})

_PREFIJOS_BASURA = ("actualizar@", "noreply@", "no-reply@", "test@", "ejemplo@")
_DOMINIOS_TYPO = frozenset({
    "gmaiil.com",
    "gmal.com",
    "gmial.com",
    "hotmal.com",
    "hotamil.com",
    "outlok.com",
    "yaho.com",
})

CANALES_NACIONALES_RESPALDO: list[tuple[str, str, str, str]] = [
    (
        "info@asociacionusuariossanitas.com",
        "EPS Sanitas",
        "Asociación de Usuarios Sanitas (Asousanitas)",
        "Nacional",
    ),
    (
        "direccion@asociacionusuariossanitas.com",
        "EPS Sanitas",
        "Asociación de Usuarios Sanitas (Asousanitas)",
        "Nacional",
    ),
    (
        "asousuarios@saludtotal.com.co",
        "Salud Total EPS",
        "Asociación de Usuarios Salud Total EPS",
        "Nacional",
    ),
    (
        "asufamisanar@famisanar.com.co",
        "Famisanar EPS",
        "Asociación de Usuarios Famisanar (Asufamisanar)",
        "Nacional",
    ),
    (
        "asucom@compensarsalud.com",
        "Compensar EPS",
        "Asociación de Usuarios Compensar (ASUCOM)",
        "Nacional",
    ),
    (
        "cepartciudadana@sura.com.co",
        "EPS Sura",
        "Participación Ciudadana / Asociación de Usuarios EPS Sura",
        "Nacional",
    ),
    (
        "participacion.social@nuevaeps.com.co",
        "Nueva EPS",
        "Participación Social / Asociaciones de Usuarios Nueva EPS",
        "Nacional",
    ),
]


def _sin_acentos_mayus(texto: str) -> str:
    norm = unicodedata.normalize("NFD", texto or "")
    limpio = "".join(ch for ch in norm if unicodedata.category(ch) != "Mn")
    return " ".join(limpio.upper().split())


def normalizar_eps(raw_eps: str | None) -> str:
    """Agrupa variantes oficiales del nombre de cada EPS bajo una etiqueta uniforme."""
    limpio = limpiar_texto(raw_eps)
    if not limpio:
        return ""
    u = _sin_acentos_mayus(limpio)
    if "NUEVA" in u and ("EPS" in u or "EMPRESA PROMOTORA" in u):
        return "Nueva EPS"
    if "SANITAS" in u:
        return "EPS Sanitas"
    if "SURAMERICANA" in u or "SURA" in u:
        return "EPS Sura"
    if "SALUD TOTAL" in u or "SALUDTOTAL" in u:
        return "Salud Total EPS"
    if "COOSALUD" in u:
        return "Coosalud EPS"
    if "FAMISANAR" in u:
        return "Famisanar EPS"
    if "COMPENSAR" in u:
        return "Compensar EPS"
    if "MUTUAL SER" in u or "MUTUALSER" in u:
        return "Mutual Ser EPS"
    return limpio


def es_eps_prioritaria(eps_norm: str) -> bool:
    return eps_norm in EPS_PRIORITARIAS


def es_email_valido_outreach(email: str) -> bool:
    """Filtra correos vacíos, prefijos de ejemplo/sistema y typos evidentes de dominio."""
    correo = (email or "").strip().lower()
    if not correo or "@" not in correo:
        return False
    if any(correo.startswith(pref) for pref in _PREFIJOS_BASURA):
        return False
    _, _, dominio = correo.partition("@")
    return "." in dominio and dominio not in _DOMINIOS_TYPO


def _col_de_celda(ref: str) -> str:
    return "".join(ch for ch in ref if ch.isalpha())


def _leer_shared_strings(z: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in z.namelist():
        return []
    root = ET.fromstring(z.read("xl/sharedStrings.xml"))
    return [
        "".join(t.text or "" for t in si.iter() if t.tag.endswith("}t"))
        for si in root
    ]


def _extraer_valor_celda(celda: ET.Element, shared_strings: list[str]) -> str:
    tipo = celda.attrib.get("t")
    v_el = next((ch for ch in celda if ch.tag.endswith("}v")), None)
    is_el = next((ch for ch in celda if ch.tag.endswith("}is")), None)
    if tipo == "s" and v_el is not None and v_el.text is not None:
        idx = int(v_el.text)
        return shared_strings[idx].strip() if 0 <= idx < len(shared_strings) else ""
    if is_el is not None:
        return "".join(x.text or "" for x in is_el.iter() if x.tag.endswith("}t")).strip()
    if v_el is not None and v_el.text is not None:
        return v_el.text.strip()
    return ""


def leer_hojas_xlsx(content: bytes) -> list[tuple[str, list[dict[str, str]]]]:
    """Lee todas las hojas no vacías de un archivo .xlsx sin depender de openpyxl."""
    hojas: list[tuple[str, list[dict[str, str]]]] = []
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        shared_strings = _leer_shared_strings(z)
        nombres: list[str] = []
        if "xl/workbook.xml" in z.namelist():
            wb = ET.fromstring(z.read("xl/workbook.xml"))
            nombres = [
                el.attrib.get("name") or f"Hoja{idx}"
                for idx, el in enumerate(
                    (e for e in wb.iter() if e.tag.endswith("}sheet")), start=1
                )
            ]
        sheet_paths = sorted(
            n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n)
        )
        for idx, path in enumerate(sheet_paths):
            nombre = nombres[idx] if idx < len(nombres) else f"Hoja{idx + 1}"
            sroot = ET.fromstring(z.read(path))
            filas: list[dict[str, str]] = []
            for r_el in sroot.iter():
                if not r_el.tag.endswith("}row"):
                    continue
                fila: dict[str, str] = {}
                for celda in r_el:
                    col = _col_de_celda(celda.attrib.get("r", ""))
                    if not col:
                        continue
                    val = _extraer_valor_celda(celda, shared_strings)
                    if val:
                        fila[col] = val
                if fila:
                    filas.append(fila)
            if filas:
                hojas.append((nombre, filas))
    return hojas


def leer_hoja_xlsx(content: bytes, sheet_idx: int = 1) -> list[dict[str, str]]:
    """Lee una hoja específica (base 1) de un .xlsx."""
    hojas = leer_hojas_xlsx(content)
    pos = sheet_idx - 1
    if 0 <= pos < len(hojas):
        return hojas[pos][1]
    return []


def _construir_registro(
    *,
    email: str,
    eps: str,
    nombre_entidad: str = "",
    contacto: str = "",
    ciudad: str = "",
    departamento: str = "",
    telefono: str = "",
    fuente: str,
) -> dict:
    eps_norm = normalizar_eps(eps)
    return {
        "email": email.strip().lower(),
        "eps": eps_norm,
        "nombre_entidad": limpiar_texto(nombre_entidad),
        "contacto": limpiar_texto(contacto),
        "ciudad": limpiar_texto(ciudad),
        "departamento": limpiar_texto(departamento),
        "telefono": limpiar_texto(telefono),
        "es_prioritaria": "Si" if es_eps_prioritaria(eps_norm) else "No",
        "fuente": fuente,
    }


def _detectar_mapa_columnas(fila: dict[str, str]) -> dict[str, str]:
    """Mapea letras de columna ('A', 'B'...) a nombres lógicos según encabezados."""
    mapa: dict[str, str] = {}
    for col, raw_hdr in fila.items():
        h = _sin_acentos_mayus(raw_hdr)
        if any(k in h for k in ("EAPB", "NOMBRE EPS", "ENTIDAD")) or h == "EPS":
            mapa.setdefault("eps", col)
        elif "DEPARTAMENTO" in h or "DEPTO" in h or "SUCURSAL" in h:
            mapa.setdefault("departamento", col)
        elif "MUNICIPIO" in h or "CIUDAD" in h:
            mapa.setdefault("ciudad", col)
        elif "ASOCIACION" in h or "ALIANZA" in h:
            mapa.setdefault("nombre_entidad", col)
        elif any(k in h for k in ("CONTACTO", "PRESIDENTE", "REPRESENTANTE", "NOMBRE")):
            mapa.setdefault("contacto", col)
        elif "CORREO" in h or "EMAIL" in h or "E-MAIL" in h:
            mapa.setdefault("email", col)
        elif "TELEFONO" in h or "CELULAR" in h:
            mapa.setdefault("telefono", col)
    return mapa


def parsear_supersalud(filas: list[dict[str, str]]) -> list[dict]:
    """Parsea las filas del Excel oficial de la Supersalud."""
    idx_header = -1
    mapa: dict[str, str] = {}
    for idx, fila in enumerate(filas[:15]):
        cand = _detectar_mapa_columnas(fila)
        if "eps" in cand and "email" in cand:
            idx_header = idx
            mapa = cand
            break
    if idx_header < 0:
        return []

    registros: list[dict] = []
    for fila in filas[idx_header + 1 :]:
        raw_email = fila.get(mapa["email"], "")
        emails = extraer_emails(raw_email)
        if not emails:
            continue
        eps = fila.get(mapa.get("eps", ""), "")
        if not eps:
            continue
        for email in emails:
            registros.append(
                _construir_registro(
                    email=email,
                    eps=eps,
                    nombre_entidad=fila.get(mapa.get("nombre_entidad", ""), ""),
                    contacto=fila.get(mapa.get("contacto", ""), ""),
                    ciudad=fila.get(mapa.get("ciudad", ""), ""),
                    departamento=fila.get(mapa.get("departamento", ""), ""),
                    telefono=fila.get(mapa.get("telefono", ""), ""),
                    fuente="Supersalud (Directorio Nacional)",
                )
            )
    return registros


def _limpiar_celda_html(fragmento: str) -> str:
    sin_tags = re.sub(r"<[^>]+>", " ", fragmento)
    return " ".join(html.unescape(sin_tags).split()).strip()


def parsear_coosalud_html(html_text: str) -> list[dict]:
    """Extrae correos de asociaciones/representantes desde las tablas HTML de Coosalud."""
    registros: list[dict] = []
    tablas = re.findall(r"<table[^>]*>(.*?)</table>", html_text, re.S | re.I)
    for tabla in tablas:
        trs = re.findall(r"<tr[^>]*>(.*?)</tr>", tabla, re.S | re.I)
        if len(trs) < 2:
            continue
        encabezados = [
            _limpiar_celda_html(td)
            for td in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", trs[0], re.S | re.I)
        ]
        mapa = _detectar_mapa_columnas({str(i): h for i, h in enumerate(encabezados)})
        for tr in trs[1:]:
            celdas = [
                _limpiar_celda_html(td)
                for td in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S | re.I)
            ]
            if not celdas:
                continue
            fila_str = {str(i): c for i, c in enumerate(celdas)}
            emails_celda = (
                extraer_emails(fila_str.get(mapa["email"], ""))
                if "email" in mapa
                else extraer_emails(" ".join(celdas))
            )
            # Excluir correos corporativos internos de funcionarios de la EPS (@coosalud.com).
            emails = [e for e in emails_celda if not e.endswith("@coosalud.com")]
            if not emails:
                continue
            ciudad = fila_str.get(mapa.get("ciudad", ""), "")
            departamento = fila_str.get(mapa.get("departamento", ""), "")
            nombre_entidad = fila_str.get(mapa.get("nombre_entidad", ""), "")
            contacto = fila_str.get(mapa.get("contacto", ""), "")
            telefono = fila_str.get(mapa.get("telefono", ""), "")
            if not nombre_entidad:
                nombre_entidad = f"Asociación de Usuarios Coosalud {ciudad}".strip()
            for email in emails:
                registros.append(
                    _construir_registro(
                        email=email,
                        eps="Coosalud EPS",
                        nombre_entidad=nombre_entidad,
                        contacto=contacto,
                        ciudad=ciudad,
                        departamento=departamento,
                        telefono=telefono,
                        fuente="Coosalud (ASODEUS)",
                    )
                )
    return registros


def parsear_mutualser_xlsx(content: bytes) -> list[dict]:
    """Extrae contactos de asociaciones desde todas las hojas del Excel de Mutualser."""
    registros: list[dict] = []
    for _nombre_hoja, filas in leer_hojas_xlsx(content):
        if len(filas) < 2:
            continue
        mapa = _detectar_mapa_columnas(filas[0])
        for fila in filas[1:]:
            if "email" in mapa:
                emails = extraer_emails(fila.get(mapa["email"], ""))
            else:
                emails = extraer_emails(" ".join(fila.values()))
            if not emails:
                continue
            ciudad = fila.get(mapa.get("ciudad", ""), "")
            for email in emails:
                registros.append(
                    _construir_registro(
                        email=email,
                        eps="Mutual Ser EPS",
                        nombre_entidad=fila.get(mapa.get("nombre_entidad", ""), "")
                        or f"Asociación Mutual Ser EPS {ciudad}".strip(),
                        contacto=fila.get(mapa.get("contacto", ""), ""),
                        ciudad=ciudad,
                        departamento=fila.get(mapa.get("departamento", ""), ""),
                        telefono=fila.get(mapa.get("telefono", ""), ""),
                        fuente="Mutualser (Directorio 2026)",
                    )
                )
    return registros


def parsear_sanitas_pdf(pdf_bytes: bytes) -> list[dict]:
    """Extrae correos y contexto básico del PDF de Integrantes de Asousanitas 2025."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    lineas = [
        linea.strip()
        for pagina in doc
        for linea in pagina.get_text().splitlines()
        if linea.strip()
    ]
    registros: list[dict] = []
    for idx, linea in enumerate(lineas):
        emails = extraer_emails(linea)
        if not emails:
            continue
        contexto_prev = " ".join(lineas[max(0, idx - 3) : idx])
        ciudad = ""
        m_sede = re.search(r"Sede\s+([A-Za-zÁÉÍÓÚÑáéíóúñ ]+)", contexto_prev)
        if m_sede:
            ciudad = m_sede.group(1).strip()
        for email in emails:
            registros.append(
                _construir_registro(
                    email=email,
                    eps="EPS Sanitas",
                    nombre_entidad=f"Asociación de Usuarios Sanitas {ciudad}".strip(),
                    contacto="",
                    ciudad=ciudad,
                    departamento="",
                    telefono="",
                    fuente="EPS Sanitas (PDF 2025)",
                )
            )
    return registros


def canales_nacionales_respaldo() -> list[dict]:
    """Canales nacionales verificados de respaldo si no figuran en los directorios."""
    return [
        _construir_registro(
            email=email,
            eps=eps,
            nombre_entidad=nombre,
            ciudad=ciudad,
            fuente="Canal nacional verificado",
        )
        for email, eps, nombre, ciudad in CANALES_NACIONALES_RESPALDO
    ]


def _puntaje_completitud(fila: dict) -> tuple[int, int]:
    llenos = sum(
        1
        for k in ("nombre_entidad", "contacto", "ciudad", "departamento", "telefono")
        if fila.get(k)
    )
    no_respaldo = 0 if "respaldo" in (fila.get("fuente") or "").lower() else 1
    return (no_respaldo, llenos)


def deduplicar_y_enriquecer(filas: list[dict]) -> list[dict]:
    """Valida emails, deduplica conservando el registro más completo y ordena."""
    mejores: dict[str, dict] = {}
    for fila in filas:
        email = (fila.get("email") or "").strip().lower()
        if not es_email_valido_outreach(email):
            continue
        candidato = {**fila, "email": email}
        actual = mejores.get(email)
        if actual is None or _puntaje_completitud(candidato) > _puntaje_completitud(actual):
            mejores[email] = candidato

    return sorted(
        mejores.values(),
        key=lambda f: (
            0 if f.get("es_prioritaria") == "Si" else 1,
            f.get("eps", ""),
            f.get("departamento", ""),
            f.get("ciudad", ""),
            f.get("email", ""),
        ),
    )


def exportar_csv(ruta: Path, filas: list[dict]) -> int:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CAMPOS_CSV)
        writer.writeheader()
        for fila in filas:
            writer.writerow({c: fila.get(c, "") for c in CAMPOS_CSV})
    return len(filas)


def _descargar_bytes(client: httpx.Client, url: str) -> bytes | None:
    try:
        r = client.get(url, follow_redirects=True)
        r.raise_for_status()
        return r.content
    except Exception as e:  # noqa: BLE001 - una fuente caída no debe abortar las demás
        print(f"[AVISO] No se pudo descargar {url}: {e}", file=sys.stderr)
        return None


def ejecutar(salida_dir: Path, timeout: float = 25.0) -> dict[str, object]:
    """Descarga todas las fuentes oficiales, consolida y exporta los dos CSV."""
    brutos: list[dict] = []
    headers = {"User-Agent": "Mozilla/5.0"}
    with httpx.Client(timeout=timeout, headers=headers) as client:
        ss_bytes = _descargar_bytes(client, URL_SUPERSALUD)
        if ss_bytes:
            brutos.extend(parsear_supersalud(leer_hoja_xlsx(ss_bytes, 1)))

        coo_bytes = _descargar_bytes(client, URL_COOSALUD)
        if coo_bytes:
            brutos.extend(parsear_coosalud_html(coo_bytes.decode("utf-8", errors="ignore")))

        ms_bytes = _descargar_bytes(client, URL_MUTUALSER)
        if ms_bytes:
            brutos.extend(parsear_mutualser_xlsx(ms_bytes))

        san_bytes = _descargar_bytes(client, URL_SANITAS_PDF)
        if san_bytes:
            try:
                brutos.extend(parsear_sanitas_pdf(san_bytes))
            except Exception as e:  # noqa: BLE001
                print(f"[AVISO] No se pudo parsear PDF de Sanitas: {e}", file=sys.stderr)

    brutos.extend(canales_nacionales_respaldo())
    todas = deduplicar_y_enriquecer(brutos)
    prioritarias = [f for f in todas if f.get("es_prioritaria") == "Si"]

    ruta_prior = salida_dir / "asociaciones_eps_prioritarias.csv"
    ruta_todas = salida_dir / "asociaciones_eps_todas.csv"
    exportar_csv(ruta_prior, prioritarias)
    exportar_csv(ruta_todas, todas)

    conteo_prior = Counter(f["eps"] for f in prioritarias)
    return {
        "total_todas": len(todas),
        "total_prioritarias": len(prioritarias),
        "por_eps_prioritaria": dict(conteo_prior.most_common()),
        "ruta_prioritarias": str(ruta_prior),
        "ruta_todas": str(ruta_todas),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Consolida Asociaciones de Usuarios de EPS desde Supersalud y portales EPS."
    )
    parser.add_argument(
        "--salida",
        default="storage/outreach",
        help="Directorio de salida para los CSV (default: storage/outreach).",
    )
    args = parser.parse_args()
    resumen = ejecutar(Path(args.salida))
    print(f"Total consolidado (todas las EPS): {resumen['total_todas']} -> {resumen['ruta_todas']}")
    print(f"Total EPS prioritarias: {resumen['total_prioritarias']} -> {resumen['ruta_prioritarias']}")
    print("Desglose EPS prioritarias:")
    for eps, cnt in resumen["por_eps_prioritaria"].items():
        print(f"  - {eps}: {cnt}")


if __name__ == "__main__":
    main()
