"""Extractor de directorios públicos oficiales (datos.gov.co) para outreach B2G / B2B.

Consulta la API pública Socrata de www.datos.gov.co (sin claves ni scraping
prohibido), limpia y valida correos institucionales, deduplica por email y
exporta CSVs listos para importar en Brevo o Resend.

Uso típico:
    python scripts/extraer_directorio_outreach.py --segmento all
    python scripts/extraer_directorio_outreach.py --segmento personerias --limite 1000
    python scripts/extraer_directorio_outreach.py --segmento firmas_abogados --solo-institucionales
"""
from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

import httpx

SOCRATA_BASE = "https://www.datos.gov.co/resource/{dataset_id}.json"

# Columnas estandarizadas del CSV (compatibles con merge tags de Brevo/Resend).
CAMPOS_CSV = [
    "email",
    "nombre_entidad",
    "contacto",
    "ciudad",
    "departamento",
    "telefono",
    "segmento",
    "fuente",
]

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

# Valores basura frecuentes en datasets públicos de Colombia.
_VALORES_VACIOS = frozenset({
    "",
    "no provisto",
    "no registra",
    "no aplica",
    "n/a",
    "na",
    "ninguno",
    "ninguna",
    "sin definir",
    "sin informacion",
    "sin información",
    "null",
    "none",
    "-",
})

# Dominios de correo personal/gratuito (para el filtro opcional --solo-institucionales).
_DOMINIOS_GRATUITOS = frozenset({
    "gmail.com",
    "hotmail.com",
    "hotmail.es",
    "outlook.com",
    "outlook.es",
    "live.com",
    "yahoo.com",
    "yahoo.es",
    "icloud.com",
    "protonmail.com",
    "aol.com",
})

# Definición de segmentos y sus datasets verificados en www.datos.gov.co.
SEGMENTOS: dict[str, dict] = {
    "personerias": {
        "dataset_id": "4ex9-j3n8",
        "fuente": "datos.gov.co (SECOP II - Entidades)",
        "params": {"es_entidad": "Si", "esta_activa": "Si", "$q": "PERSONERIA"},
        "filtro_nombre": "PERSONER",
    },
    "consultorios": {
        "dataset_id": "4cym-4b76",
        "fuente": "datos.gov.co (MinJusticia - Consultorios Jurídicos)",
        "params": {},
        "filtro_nombre": None,
    },
    "conciliacion": {
        "dataset_id": "7p9a-zd9k",
        "fuente": "datos.gov.co (MinJusticia - Centros de Conciliación)",
        "params": {},
        "filtro_nombre": None,
    },
    "secretarias_salud": {
        "dataset_id": "ideb-ck93",
        "fuente": "datos.gov.co (Comunidad Salud - Secretarías de Salud)",
        "params": {},
        "filtro_nombre": None,
    },
    "firmas_abogados": {
        "dataset_id": "4ex9-j3n8",
        "fuente": "datos.gov.co (SECOP II - Proveedores Jurídicos)",
        "params": {"es_proveedor": "Si", "esta_activa": "Si", "$q": "ABOGADOS"},
        "filtro_nombre": "ABOGAD",
    },
}


def limpiar_texto(valor: str | None) -> str:
    """Limpia espacios y descarta marcadores vacíos ('No Provisto', 'N/A', etc.)."""
    texto = " ".join(str(valor or "").split()).strip()
    if texto.lower() in _VALORES_VACIOS:
        return ""
    return texto


def extraer_emails(valor: str | None) -> list[str]:
    """Extrae todos los correos válidos de una celda y los normaliza a minúsculas."""
    if not valor:
        return []
    encontrados: list[str] = []
    vistos: set[str] = set()
    for match in _EMAIL_RE.findall(str(valor)):
        email = match.strip().rstrip(".").lower()
        if email and email not in vistos:
            vistos.add(email)
            encontrados.append(email)
    return encontrados


def es_correo_gratuito(email: str) -> bool:
    """True si el correo pertenece a un proveedor personal gratuito (gmail, hotmail...)."""
    _, _, dominio = (email or "").strip().lower().partition("@")
    return dominio in _DOMINIOS_GRATUITOS


def normalizar_fila(segmento: str, raw: dict) -> list[dict]:
    """Convierte una fila cruda de Socrata en 0 o más filas normalizadas (una por correo)."""
    meta = SEGMENTOS[segmento]
    fuente = meta["fuente"]
    filtro_nombre = meta.get("filtro_nombre")

    if segmento in ("personerias", "firmas_abogados"):
        nombre = limpiar_texto(raw.get("nombre_entidad"))
        if filtro_nombre and filtro_nombre not in nombre.upper():
            return []
        contacto = limpiar_texto(raw.get("nombre_representante_legal"))
        ciudad = limpiar_texto(raw.get("ciudad"))
        departamento = limpiar_texto(raw.get("departamento"))
        telefono = limpiar_texto(raw.get("numero_fax"))
        emails = extraer_emails(raw.get("correo_electronico"))
        if not emails:
            emails = extraer_emails(raw.get("correo_representante_legal"))
    elif segmento == "consultorios":
        nombre = limpiar_texto(raw.get("universidad"))
        contacto = limpiar_texto(raw.get("director_consultorio_jur"))
        ciudad = limpiar_texto(raw.get("ciudad"))
        departamento = limpiar_texto(raw.get("departamento"))
        telefono = limpiar_texto(raw.get("telefono_celular"))
        emails = extraer_emails(raw.get("correo_electronico_dir"))
    elif segmento == "conciliacion":
        nombre = limpiar_texto(raw.get("nombre"))
        contacto = limpiar_texto(raw.get("clase_centro"))
        ciudad = limpiar_texto(raw.get("ciudad"))
        departamento = limpiar_texto(raw.get("departamento"))
        telefono = limpiar_texto(raw.get("tel_fono_centro"))
        emails = extraer_emails(raw.get("correo_centro"))
    elif segmento == "secretarias_salud":
        nombre = limpiar_texto(raw.get("nomentidad"))
        contacto = ""
        ciudad = limpiar_texto(raw.get("nomubicacion"))
        departamento = limpiar_texto(raw.get("depto"))
        telefono = ""
        emails = extraer_emails(raw.get("nomemail_1")) + extraer_emails(raw.get("nomemail_2"))
    else:
        return []

    filas: list[dict] = []
    for email in emails:
        filas.append({
            "email": email,
            "nombre_entidad": nombre,
            "contacto": contacto,
            "ciudad": ciudad,
            "departamento": departamento,
            "telefono": telefono,
            "segmento": segmento,
            "fuente": fuente,
        })
    return filas


def deduplicar_contactos(
    filas: list[dict], solo_institucionales: bool = False
) -> list[dict]:
    """Deduplica por email en minúsculas y aplica opcionalmente el filtro institucional."""
    resultado: list[dict] = []
    vistos: set[str] = set()
    for fila in filas:
        email = (fila.get("email") or "").strip().lower()
        if not email or email in vistos:
            continue
        if solo_institucionales and es_correo_gratuito(email):
            continue
        vistos.add(email)
        resultado.append({**fila, "email": email})
    return resultado


def descargar_segmento(
    segmento: str,
    limite: int = 1000,
    tamanio_pagina: int = 200,
    timeout: float = 45.0,
) -> list[dict]:
    """Descarga registros paginados de un segmento desde datos.gov.co."""
    meta = SEGMENTOS[segmento]
    url = SOCRATA_BASE.format(dataset_id=meta["dataset_id"])
    crudos: list[dict] = []
    offset = 0
    with httpx.Client(timeout=timeout) as client:
        while len(crudos) < limite:
            pedir = min(tamanio_pagina, limite - len(crudos))
            params = {**meta["params"], "$limit": pedir, "$offset": offset}
            try:
                resp = client.get(url, params=params)
                resp.raise_for_status()
            except httpx.TimeoutException:
                if crudos:
                    break
                raise
            lote = resp.json()
            if not isinstance(lote, list) or not lote:
                break
            crudos.extend(lote)
            if len(lote) < pedir:
                break
            offset += len(lote)
    return crudos


def exportar_csv(ruta: Path, filas: list[dict]) -> int:
    """Exporta las filas al CSV en UTF-8 con BOM (compatible con Excel y Brevo)."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CAMPOS_CSV)
        writer.writeheader()
        for fila in filas:
            writer.writerow({campo: fila.get(campo, "") for campo in CAMPOS_CSV})
    return len(filas)


def ejecutar_extraccion(
    segmentos: list[str],
    salida_dir: Path,
    limite: int = 1000,
    solo_institucionales: bool = False,
) -> dict[str, int]:
    """Descarga, normaliza, deduplica y exporta cada segmento solicitado."""
    resumen: dict[str, int] = {}
    for seg in segmentos:
        crudos = descargar_segmento(seg, limite=limite)
        normalizadas: list[dict] = []
        for raw in crudos:
            normalizadas.extend(normalizar_fila(seg, raw))
        limpias = deduplicar_contactos(
            normalizadas, solo_institucionales=solo_institucionales
        )
        ruta = salida_dir / f"{seg}.csv"
        exportar_csv(ruta, limpias)
        resumen[seg] = len(limpias)
    return resumen


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extrae directorios públicos de datos.gov.co para campañas de outreach."
    )
    parser.add_argument(
        "--segmento",
        choices=["all", *SEGMENTOS.keys()],
        default="all",
        help="Segmento a descargar (default: all).",
    )
    parser.add_argument(
        "--salida",
        default="storage/outreach",
        help="Carpeta destino para los archivos CSV (default: storage/outreach).",
    )
    parser.add_argument(
        "--limite",
        type=int,
        default=1000,
        help="Máximo de filas a consultar por segmento (default: 1000).",
    )
    parser.add_argument(
        "--solo-institucionales",
        action="store_true",
        help="Excluye correos gratuitos (@gmail.com, @hotmail.com, etc.).",
    )
    args = parser.parse_args()

    elegidos = list(SEGMENTOS.keys()) if args.segmento == "all" else [args.segmento]
    salida_dir = Path(args.salida)
    resumen = ejecutar_extraccion(
        elegidos,
        salida_dir=salida_dir,
        limite=args.limite,
        solo_institucionales=args.solo_institucionales,
    )
    print("Extracción completada:")
    for seg, total in resumen.items():
        print(f"  - {seg}: {total} contactos -> {salida_dir / f'{seg}.csv'}")


if __name__ == "__main__":
    main()
