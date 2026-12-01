import logging
import re
import time
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

logger = logging.getLogger(__name__)

# Reintentos de conexión en el arranque: en Render, Postgres puede recién
# reiniciarse justo al desplegar y la primera conexión SSL falla ("SSL
# connection has been closed unexpectedly") -> el boot abortaba con status 3.
DB_REINTENTOS = 6
DB_ESPERA_SEG = 8  # cubre hasta ~48 s; Render espera ~60 s por el /health

# Diagnóstico: último resultado de la migración (persistido en memoria y
# expuesto por /health) para detectar fallos silenciosos en prod sin logs.
_ULTIMA_MIGRACION: dict = {}


def _ensure_sqlite_dir(db_url: str) -> None:
    """Crea el directorio padre del archivo SQLite si no existe.

    Soporta URLs tipo sqlite:///./storage/tutelas.db y
    sqlite:////data/tutelas.db (volumen montado en /data, ej. Render o VPS).
    Sin esto, SQLite falla si el directorio no existe.
    """
    if not db_url.startswith("sqlite"):
        return
    # Extrae la ruta del archivo: después de sqlite:///
    raw = db_url.split("sqlite:///")[-1].split("?")[0].split(";")[0]
    # Quita prefijo +aiosqlite si estuviera en la ruta
    raw = raw.replace("+aiosqlite", "")
    if raw and raw != ":memory:":
        Path(raw).parent.mkdir(parents=True, exist_ok=True)


_ensure_sqlite_dir(settings.database_url)

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

# Neon pooler cierra conexiones inactivas -> pool_pre_ping verifica antes de usar
engine_kwargs = {"connect_args": connect_args}
if not settings.database_url.startswith("sqlite"):
    engine_kwargs.update({
        "pool_pre_ping": True,
        "pool_recycle": 300,  # reciclar cada 5 min (Neon cierra a los ~5 min)
    })

engine = create_engine(
    settings.database_url.replace("+aiosqlite", ""),
    echo=False,
    **engine_kwargs,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def init_db() -> bool:
    """Crea las tablas y ajusta el esquema. Devuelve True si la BD respondió.

    Nunca aborta el arranque: si la base no responde tras los reintentos se
    loguea el error y la app arranca igual, en modo degradado.

    Antes propagaba la excepción ("la app no debe arrancar sin base de datos"),
    pero eso convertía una caída del proveedor en un bucle de reinicios: uvicorn
    salía con status 3, Render reintentaba el contenedor y el servicio quedaba
    muerto sin que nadie lo viera. Arrancar degradado es mejor: ``/health``
    reporta ``database: unreachable`` (el monitor grita) y el webhook devuelve
    500 para que Meta reintente en vez de perder los mensajes.
    """
    import app.models  # noqa: F401

    return _crear_tablas_con_reintentos()


def _crear_tablas_con_reintentos() -> bool:
    """Crea las tablas reconectando con backoff si el gestor está reiniciando.

    El fallo suele ser transitorio: se reintenta con una pausa corta. Si tras
    agotar los intentos la base sigue caída, se loguea y se devuelve False (el
    llamador decide cómo degradar). Nunca lanza.
    """
    from sqlalchemy import exc

    ultimo_error = None
    for intento in range(1, DB_REINTENTOS + 1):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
                _migrar_esquema(conn)
            Base.metadata.create_all(bind=engine)
            _asegurar_rls_postgres(engine)
            return True
        except exc.OperationalError as e:
            ultimo_error = e
            logger.warning(
                f"Base de datos no disponible (intento {intento}/{DB_REINTENTOS}): "
                f"{e.__cause__ or e}"
            )
            if intento < DB_REINTENTOS:
                time.sleep(DB_ESPERA_SEG)
    logger.error(
        "Base de datos no disponible tras %s intentos: %s. "
        "Se arranca en modo DEGRADADO (la app sigue arriba; /health lo reporta).",
        DB_REINTENTOS,
        ultimo_error,
    )
    return False


def _migrar_esquema(conn):
    """Ajustes de esquema idempotentes para tablas ya creadas.

    ``create_all`` no agrega columnas a tablas existentes; estas migraciones
    ligeras las añaden sin borrar datos. Best-effort: si algo falla se loguea
    y se continúa con el arranque (nunca se pierden datos).

    IMPORTANTE: el DDL se hace commit explícitamente. En SQLite se autocomitea
    (por eso pasa desapercibido en local), pero en PostgreSQL los ALTER TABLE
    dentro de una transacción se revierten al cerrar la conexión si no se
    confirman — y además, un error en una ALTER aborta la transacción y
    **revierte también las ALTER anteriores**: por eso una sola columna con DDL
    inválido (``DEFAULT 0`` en un BOOLEAN) dejaba el dashboard admin con
    ``es_bot``/``user_agent`` faltantes -> 500 al cargar.
    """
    resultado = {"ok": False, "detalle": "", "tablas": [], "columnas": {}, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        inspector = inspect(conn)
        tablas_existentes = set(inspector.get_table_names())
        resultado["tablas"] = sorted(tablas_existentes)

        if "visitas_landing" in tablas_existentes:
            columnas = {c["name"] for c in inspector.get_columns("visitas_landing")}
            resultado["columnas"] = sorted(columnas)
            if "user_agent" not in columnas:
                conn.execute(text("ALTER TABLE visitas_landing ADD COLUMN user_agent VARCHAR(500)"))
            if "es_bot" not in columnas:
                # DEFAULT 0 rompe en PostgreSQL: es_bot es BOOLEAN y PG rechaza
                # el literal entero (DatatypeMismatch). SQLite sí lo acepta, pero
                # "false" es válido en ambos dialectos y evita el doble estándar.
                conn.execute(text("ALTER TABLE visitas_landing ADD COLUMN es_bot BOOLEAN NOT NULL DEFAULT false"))
        if "mensajes_whatsapp" in tablas_existentes:
            columnas = {c["name"] for c in inspector.get_columns("mensajes_whatsapp")}
            resultado["columnas"] = sorted(columnas)
            if "metadata_json" not in columnas:
                conn.execute(text("ALTER TABLE mensajes_whatsapp ADD COLUMN metadata_json TEXT"))
            if "envio_estado" not in columnas:
                # NULL = mensaje entrante cuyo envío aún no se midió (histórico).
                conn.execute(text("ALTER TABLE mensajes_whatsapp ADD COLUMN envio_estado VARCHAR(20)"))
        if "users" in tablas_existentes:
            columnas = {c["name"] for c in inspector.get_columns("users")}
            resultado["columnas"] = sorted(columnas)
            # Seguimiento de usuarios que quedaron a la espera. create_all no
            # agrega columnas a tablas ya creadas.
            if "recordatorio_enviado_at" not in columnas:
                conn.execute(text("ALTER TABLE users ADD COLUMN recordatorio_enviado_at TIMESTAMP"))
            if "recordatorio_estado" not in columnas:
                conn.execute(text("ALTER TABLE users ADD COLUMN recordatorio_estado VARCHAR(50)"))
            # DEFAULT 0 rompe en PostgreSQL (BOOLEAN + literal entero).
            if "no_mensajes_proactivos" not in columnas:
                conn.execute(text("ALTER TABLE users ADD COLUMN no_mensajes_proactivos BOOLEAN NOT NULL DEFAULT false"))
        resultado["ok"] = True
    except Exception as e:  # noqa: BLE001 - la migración nunca debe impedir el boot
        logger.warning(f"No se pudo ajustar el esquema: {e}")
        resultado["detalle"] = str(e)[:300]
    finally:
        try:
            conn.commit()
        except Exception as e:  # noqa: BLE001
            logger.warning(f"No se pudo confirmar la migración: {e}")
            resultado["detalle"] = f"{resultado['detalle']}; commit: {str(e)[:150]}"
    _ULTIMA_MIGRACION.update(resultado)
    return resultado


_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_ROLES_PUBLICOS_SUPABASE = frozenset({"anon", "authenticated"})


def _asegurar_rls_postgres(motor) -> dict:
    """Activa RLS y revoca privilegios públicos en PostgreSQL/Supabase.

    Idempotente y best-effort: SQLAlchemy usa el rol dueño/``postgres`` (con
    ``BYPASSRLS``), por lo que habilitar ``ENABLE ROW LEVEL SECURITY`` (sin
    ``FORCE``) bloquea por completo la Data API pública (``anon`` y
    ``authenticated``) sin afectar a la aplicación.
    """
    dialecto = getattr(getattr(motor, "dialect", None), "name", None)
    if dialecto != "postgresql":
        return {"skipped": True}

    resultado: dict = {
        "ok": False,
        "tablas": [],
        "roles_revocados": [],
        "detalle": "",
    }
    try:
        with motor.connect() as conn:
            try:
                filas_tablas = conn.execute(
                    text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
                ).fetchall()
                tablas = sorted(
                    t for (t,) in filas_tablas if isinstance(t, str) and _IDENT_RE.match(t)
                )

                filas_roles = conn.execute(
                    text("SELECT rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated')")
                ).fetchall()
                roles_publicos = sorted(
                    r for (r,) in filas_roles if r in _ROLES_PUBLICOS_SUPABASE
                )

                for tabla in tablas:
                    conn.execute(text(f'ALTER TABLE public."{tabla}" ENABLE ROW LEVEL SECURITY'))
                    for rol in roles_publicos:
                        conn.execute(text(f'REVOKE ALL ON TABLE public."{tabla}" FROM {rol}'))

                for rol in roles_publicos:
                    conn.execute(
                        text(
                            f"ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM {rol}"
                        )
                    )

                conn.commit()
                resultado["ok"] = True
                resultado["tablas"] = tablas
                resultado["roles_revocados"] = roles_publicos
            except Exception as e:  # noqa: BLE001 - nunca abortar el arranque
                try:
                    conn.rollback()
                except Exception:  # noqa: BLE001
                    pass
                logger.warning(f"No se pudo asegurar RLS en PostgreSQL: {e}")
                resultado["detalle"] = str(e)[:300]
    except Exception as e:  # noqa: BLE001 - nunca abortar el arranque
        logger.warning(f"No se pudo conectar para asegurar RLS en PostgreSQL: {e}")
        resultado["detalle"] = str(e)[:300]

    _ULTIMA_MIGRACION["rls"] = resultado
    return resultado


def get_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
