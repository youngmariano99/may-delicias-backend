import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.database import Base, engine, get_db
from app.core.logging import setup_logging
from app.main import app


def test_settings_carga_variables_y_cors_origins() -> None:
    """Settings carga DATABASE_URL y parsea CORS_ORIGINS como lista saneada."""
    cfg = Settings(
        DATABASE_URL="postgresql+psycopg2://usuario:clave@localhost:5432/test_db",
        CORS_ORIGINS="http://localhost:3000, https://maydelicias.vercel.app ",
    )
    assert cfg.DATABASE_URL.startswith("postgresql+psycopg2://")
    assert cfg.cors_origins_list == [
        "http://localhost:3000",
        "https://maydelicias.vercel.app",
    ]
    assert get_settings().DATABASE_URL != ""


def test_database_engine_pool_pre_ping_y_get_db() -> None:
    """Verifica SQLAlchemy 2.0 DeclarativeBase, pool_pre_ping=True y cierre en get_db()."""
    assert engine.pool._pre_ping is True
    assert hasattr(Base, "metadata")

    gen = get_db()
    session = next(gen)
    try:
        assert session.is_active is True
    finally:
        gen.close()


def test_middleware_request_id_y_rotating_file_handler(tmp_path: Path) -> None:
    """Genera X-Request-ID único en respuesta y lo registra en archivo vía RotatingFileHandler."""
    log_file = tmp_path / "app.log"
    setup_logging(level="INFO", log_file=str(log_file), max_bytes=1024, backup_count=2)

    file_handlers = [
        h for h in logging.getLogger().handlers if isinstance(h, RotatingFileHandler)
    ]
    assert len(file_handlers) == 1

    try:
        with TestClient(app) as test_client:
            r1 = test_client.get("/openapi.json")
            r2 = test_client.get("/openapi.json")
            # Intento de log injection con CRLF debe descartarse y regenerar UUID limpio
            r3 = test_client.get("/openapi.json", headers={"X-Request-ID": "bad id\r\nFAKE"})

        req_id_1 = r1.headers.get("X-Request-ID")
        req_id_2 = r2.headers.get("X-Request-ID")
        req_id_3 = r3.headers.get("X-Request-ID")

        assert req_id_1 and req_id_2 and req_id_3
        assert req_id_1 != req_id_2
        assert "\r" not in req_id_3 and "\n" not in req_id_3 and "FAKE" not in req_id_3

        for h in logging.getLogger().handlers:
            h.flush()

        contenido = log_file.read_text(encoding="utf-8")
        assert f"req={req_id_1}" in contenido
        assert f"req={req_id_2}" in contenido
        assert "FAKE" not in contenido
    finally:
        # Restaurar configuración estándar de logging de la app
        settings = get_settings()
        setup_logging(
            level=settings.LOG_LEVEL,
            log_file=settings.LOG_FILE,
            max_bytes=settings.LOG_MAX_BYTES,
            backup_count=settings.LOG_BACKUP_COUNT,
        )
