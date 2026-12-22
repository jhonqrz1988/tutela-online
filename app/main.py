import logging
from datetime import date
from contextlib import asynccontextmanager

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from app.api.admin import NoAuthRedirect
from app.api.admin import router as admin_router
from app.api.clics import router as clics_router
from app.api.health import router as health_router
from app.api.pagos import router as pagos_router
from app.api.tutelas import router as tutelas_router
from app.api.tiktok import router as tiktok_router
from app.api.webhook_whatsapp import router as whatsapp_router
from app.config import settings
from app.database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Arranque degradado, nunca fatal: si la BD no responde, la app DEBE quedar
    # arriba para que /health lo reporte y el webhook devuelva 500 (Meta
    # reintenta) en vez de salir con status 3 y entrar en bucle de reinicios.
    bd_ok = init_db()
    if bd_ok:
        _sembrar_citas()
    else:
        logging.getLogger(__name__).error(
            "Arranque DEGRADADO: la base de datos no respondió. "
            "La app sigue arriba; /health reportará database: unreachable."
        )
    from app.api.admin import _validar_secret_key_prod
    _validar_secret_key_prod()
    from app.tasks.scheduler import iniciar_scheduler
    iniciar_scheduler()
    yield


def _sembrar_citas() -> None:
    """Siembra el catálogo de citas legales. Nunca aborta el arranque."""
    try:
        from seed_citas import seed_citas

        seed_citas()
    except Exception as e:  # noqa: BLE001 - el seed no debe tumbar el servicio
        logging.getLogger(__name__).error(f"No se pudo sembrar el catálogo de citas: {e}")


def _allowed_origins(app_url: str, cors_origins: str = "") -> list[str]:
    """Construye la lista de orígenes CORS permitidos.

    Solo se permiten orígenes explícitos: ``app_url`` más cualquier origen
    adicional configurado en ``cors_origins`` (separados por coma). Nunca se
    abre a ``*``. Los valores se normalizan recortando espacios y descartando
    entradas vacías.
    """
    origenes: list[str] = []
    for raw in [app_url, *cors_origins.split(",")]:
        valor = raw.strip()
        if valor:
            origenes.append(valor)
    return list(dict.fromkeys(origenes))


def _config_docs(es_produccion: bool) -> dict:
    """Configuración de docs para FastAPI.

    En producción se ocultan Swagger (/docs), ReDoc (/redoc) y el esquema
    OpenAPI (/openapi.json) para no exponer públicamente las rutas internas.
    """
    if es_produccion:
        return {"docs_url": None, "redoc_url": None, "openapi_url": None}
    return {"docs_url": "/docs", "redoc_url": "/redoc", "openapi_url": "/openapi.json"}


app = FastAPI(
    title="TutelApp",
    description="API para radicación automática de tutelas vía WhatsApp",
    version="0.1.0",
    lifespan=lifespan,
    **_config_docs(settings.app_url.lower().startswith("https")),
)

# CORS restringido: jamás "*". Permite app_url + orígenes extra de CORS_ORIGINS.
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins(settings.app_url, settings.cors_origins),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


_CSP_LANDING = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline' https://connect.facebook.net https://analytics.tiktok.com; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "img-src 'self' data: https://www.facebook.com https://analytics.tiktok.com; "
    "connect-src 'self' https://www.facebook.com https://connect.facebook.net https://analytics.tiktok.com https://analytics-ipv6.tiktokw.us; "
    "frame-ancestors 'none'; base-uri 'self'"
)
_CSP_ADMIN = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "connect-src 'self'; "
    "frame-ancestors 'none'; base-uri 'self'"
)
_CSP_PAGO = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "frame-ancestors 'none'; base-uri 'self'"
)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if path.startswith("/pago") or path.startswith("/admin"):
        response.headers.setdefault("Referrer-Policy", "no-referrer")
    else:
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if settings.app_url.lower().startswith("https"):
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if path.startswith("/admin"):
        response.headers.setdefault("Content-Security-Policy", _CSP_ADMIN)
    elif path.startswith("/pago"):
        response.headers.setdefault("Content-Security-Policy", _CSP_PAGO)
    else:
        response.headers.setdefault("Content-Security-Policy", _CSP_LANDING)
    return response


app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.exception_handler(NoAuthRedirect)
async def _no_auth_handler(request: Request, exc: NoAuthRedirect):
    if request.url.path.startswith("/admin/api"):
        return JSONResponse({"error": "No autorizado"}, status_code=401)
    return RedirectResponse("/admin/login", status_code=303)

app.include_router(admin_router)
app.include_router(health_router)
app.include_router(whatsapp_router)
app.include_router(tutelas_router)
app.include_router(tiktok_router)
app.include_router(clics_router)
app.include_router(pagos_router)


_LANDING_HTML = Path("app/templates/landing.html").read_text(encoding="utf-8")
_PRIVACIDAD_HTML = Path("app/templates/privacidad.html").read_text(encoding="utf-8")
_GUIA_EPS_HTML = Path("app/templates/como_poner_tutela_eps.html").read_text(encoding="utf-8")
_EPS_MEDICAMENTOS_HTML = Path("app/templates/eps_no_entrega_medicamentos.html").read_text(encoding="utf-8")
_CARTA_HTML = Path("app/static/carta/index.html")
_OBSERVATORIO_HTML = Path("app/static/observatorio/index.html")


@app.get("/", response_class=HTMLResponse)
async def pagina_inicio(request: Request):
    from app.services.visitas_service import registrar_visita_landing
    user_agent = request.headers.get("user-agent", "")
    registrar_visita_landing(str(request.query_params), user_agent)
    return HTMLResponse(_LANDING_HTML)


@app.get("/privacidad", response_class=HTMLResponse)
async def pagina_privacidad():
    return HTMLResponse(_PRIVACIDAD_HTML)


@app.get("/como-poner-una-tutela-a-la-eps", response_class=HTMLResponse)
async def pagina_guia_tutela_eps():
    return HTMLResponse(_GUIA_EPS_HTML)


@app.get("/eps-no-entrega-medicamentos", response_class=HTMLResponse)
async def pagina_eps_no_entrega_medicamentos():
    return HTMLResponse(_EPS_MEDICAMENTOS_HTML)


@app.get("/eps-no-entrega-medicamentos/", include_in_schema=False)
async def pagina_eps_no_entrega_medicamentos_slash():
    # La URL canónica no lleva slash final: redirigir permanente (301).
    return RedirectResponse("/eps-no-entrega-medicamentos", status_code=301)


@app.get("/carta")
@app.get("/carta/")
async def pagina_carta():
    # no-cache: paginas de temporada que cambian seguido; que el celular
    # revalide siempre y no muestre una version vieja guardada.
    return FileResponse(
        _CARTA_HTML,
        media_type="text/html; charset=utf-8",
        headers={"Cache-Control": "no-cache, must-revalidate"},
    )


@app.get("/observatorio")
@app.get("/observatorio/")
async def pagina_observatorio():
    return FileResponse(
        _OBSERVATORIO_HTML,
        media_type="text/html; charset=utf-8",
        headers={"Cache-Control": "no-cache, must-revalidate"},
    )


_GOOGLE_VERIFY_CONTENT = "google-site-verification: google06550146ee012678.html"


@app.get("/google06550146ee012678.html", response_class=Response)
async def google_site_verification():
    return Response(content=_GOOGLE_VERIFY_CONTENT, media_type="text/html")


@app.get("/robots.txt", response_class=Response)
async def robots_txt():
    base = settings.app_url.rstrip("/")
    body = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /admin\n"
        "Disallow: /pago\n"
        "Disallow: /webhook\n"
        "Disallow: /health\n"
        "\n"
        f"Sitemap: {base}/sitemap.xml\n"
    )
    return Response(content=body, media_type="text/plain")


@app.get("/sitemap.xml", response_class=Response)
async def sitemap_xml():
    base = settings.app_url.rstrip("/")
    hoy = date.today().isoformat()
    body = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"  <url><loc>{base}/</loc><lastmod>{hoy}</lastmod>"
        "<changefreq>weekly</changefreq><priority>1.0</priority></url>\n"
        f"  <url><loc>{base}/como-poner-una-tutela-a-la-eps</loc><lastmod>{hoy}</lastmod>"
        "<changefreq>monthly</changefreq><priority>0.7</priority></url>\n"
        f"  <url><loc>{base}/eps-no-entrega-medicamentos</loc><lastmod>{hoy}</lastmod>"
        "<changefreq>monthly</changefreq><priority>0.7</priority></url>\n"
        f"  <url><loc>{base}/observatorio/</loc><lastmod>{hoy}</lastmod>"
        "<changefreq>monthly</changefreq><priority>0.5</priority></url>\n"
        f"  <url><loc>{base}/privacidad</loc><lastmod>{hoy}</lastmod>"
        "<changefreq>monthly</changefreq><priority>0.3</priority></url>\n"
        "</urlset>\n"
    )
    return Response(content=body, media_type="application/xml")
