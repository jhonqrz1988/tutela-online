import re

from sqlalchemy.orm import Session

from app.models.cita_legal import CitaLegal, CitaPendiente

TEXTO_GENERICO_SALUD = "la normativa vigente sobre proteccion del derecho a la salud"


def normalizar_referencia(texto: str) -> str:
    texto = texto.lower()
    texto = re.sub(r"sentencia\s*", "", texto)
    texto = re.sub(r"art[íi]culo\s*", "art. ", texto)
    texto = re.sub(r"l[aá] ley\s*", "ley ", texto)
    texto = re.sub(r"decreto\s*", "decreto ", texto)
    texto = re.sub(r"resoluci[oó]n\s*", "resolucion ", texto)
    texto = re.sub(r"acuerdo\s*", "acuerdo ", texto)
    texto = re.sub(r"constituci[oó]n pol[íi]tica", "constitucion politica", texto)
    texto = re.sub(r"c\.p\.", "constitucion politica de colombia", texto)
    texto = re.sub(r"constitucion politica(?! de colombia\b)", "constitucion politica de colombia", texto)
    texto = re.sub(r"\bde\s+la\b", " ", texto)
    texto = re.sub(r"\bdel\b", " ", texto)
    texto = re.sub(r"[\s\-\.]+", " ", texto)
    texto = texto.strip()
    return texto


def verificar_citas(citas_extraidas: list[dict], db_session: Session, vertical: str = "salud") -> dict:
    citas_validas = []
    citas_a_revisar = []

    whitelist = {
        c.referencia_normalizada: c
        for c in db_session.query(CitaLegal)
        .filter(CitaLegal.aplica_a == vertical, CitaLegal.vigente.is_(True))
        .all()
    }

    for cita in citas_extraidas:
        ref_norm = normalizar_referencia(cita.get("referencia_textual", ""))
        match = whitelist.get(ref_norm)

        if match:
            citas_validas.append({
                "referencia": match.referencia,
                "url_fuente": match.url_fuente,
                "contexto": cita.get("contexto", ""),
                "titulo_corto": match.titulo_corto or "",
                "texto_resumen": match.texto_resumen or "",
            })
        else:
            citas_a_revisar.append(cita)

    return {"validas": citas_validas, "pendientes_revision": citas_a_revisar}


FUNDAMENTOS_LEGALES_FIJOS = """VIII. FUNDAMENTACIÓN JURÍDICA

1. Art. 11 C.P.: derecho a la vida.
2. Art. 13 C.P.: igualdad y protección a personas en debilidad manifiesta.
3. Art. 48 C.P.: seguridad social.
4. Art. 49 C.P.: acceso a los servicios de salud.
5. Art. 86 C.P. y Decreto 2591 de 1991: acción de tutela.
6. Ley Estatutaria 1751 de 2015: salud como derecho fundamental."""


def fundamentacion_juridica_extra(citas_validas: list[dict]) -> str:
    """Devuelve la fundamentación jurídica fija del documento.

    Los fundamentos son fijos (no los genera la IA) para evitar citas
    inventadas o incompletas. El parámetro se conserva por compatibilidad
    con el flujo existente.
    """
    return FUNDAMENTOS_LEGALES_FIJOS


def insertar_fundamentacion(texto_tutela: str, bloque: str) -> str:
    """Inserta el bloque de fundamentación fija antes de la sección de JURAMENTO.

    Si el texto ya trae una sección de fundamentación generada por IA, la
    reemplaza para garantizar que solo queden los fundamentos fijos.
    Si no hay sección de juramento, se anexa al final.
    """
    if not bloque:
        return texto_tutela

    texto = texto_tutela
    # Reemplaza cualquier sección previa de fundamentación jurídica (generada por IA)
    patron = re.compile(
        r"\n\s*(?:VIII\.?\s*)?(?:FUNDAMENTOS?\s+DE\s+DERECHO|FUNDAMENTACI[ÓO]N\s+JUR[ÍI]DICA)\s*\n.*?(?=\n\s*(?:IX\.|X\.|XI\.|\bJURAMENTO\b|\bPRUEBAS\b|\bNOTIFICACIONES\b|\bFIRMA\b))",
        re.IGNORECASE | re.DOTALL,
    )
    texto, reemplazos = patron.subn("\n\n" + bloque + "\n", texto, count=1)
    if reemplazos:
        return texto.strip() + "\n"

    lineas = texto.splitlines()
    for i, linea in enumerate(lineas):
        if re.search(r"juramento", linea, re.IGNORECASE):
            return "\n".join(lineas[:i]).rstrip() + "\n\n" + bloque + "\n\n" + "\n".join(lineas[i:])
    return texto.rstrip() + "\n\n" + bloque


def limpiar_texto_para_pdf(texto_tutela: str, citas_a_revisar: list[dict]) -> str:
    texto_limpio = texto_tutela
    for cita in citas_a_revisar:
        ref = cita.get("referencia_textual", "")
        if ref:
            texto_limpio = texto_limpio.replace(ref, TEXTO_GENERICO_SALUD)
    return texto_limpio


def guardar_pendientes(tutela_id: int, citas_a_revisar: list[dict], db_session: Session):
    for cita in citas_a_revisar:
        db_session.add(CitaPendiente(
            tutela_id=tutela_id,
            referencia_textual=cita.get("referencia_textual", ""),
            contexto=cita.get("contexto", ""),
        ))
    db_session.commit()