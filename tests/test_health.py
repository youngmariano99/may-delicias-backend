from collections.abc import Generator
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import engine, get_db
from app.core.exceptions import AppError, registrar_exception_handlers
from app.core.middleware import RequestIDMiddleware
from app.main import app


def test_health_check_ok(client: TestClient) -> None:
    """GET /health con PostgreSQL operativo responde 200 OK con status='ok' y database='connected'."""
    assert get_db in app.dependency_overrides
    response = client.get("/health")

    assert response.status_code == 200
    assert response.headers.get("X-Request-ID")
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"


def test_aislamiento_transaccional_savepoint_revierte_commit(db_session: Session) -> None:
    """Ejecutar db.commit() dentro de db_session usa SAVEPOINT y no persiste registros en PostgreSQL."""
    nombre_prueba = "__test_aislamiento_savepoint__"

    db_session.execute(
        text("INSERT INTO categorias (nombre) VALUES (:nombre)"),
        {"nombre": nombre_prueba},
    )
    db_session.commit()

    # Visible dentro de la sesión aislada del test tras el commit del savepoint
    en_sesion = db_session.execute(
        text("SELECT COUNT(*) FROM categorias WHERE nombre = :nombre"),
        {"nombre": nombre_prueba},
    ).scalar_one()
    assert en_sesion == 1

    # Invisible en una conexión externa (no hubo COMMIT real en PostgreSQL)
    with engine.connect() as conn_externa:
        en_bd_real = conn_externa.execute(
            text("SELECT COUNT(*) FROM categorias WHERE nombre = :nombre"),
            {"nombre": nombre_prueba},
        ).scalar_one()
    assert en_bd_real == 0


def test_health_check_bd_caida_retorna_503_md_core_002() -> None:
    """GET /health con PostgreSQL inaccesible responde 503 MD-CORE-002 sin filtrar secretos ni stack traces."""

    class _SessionCaida:
        def execute(self, *_args: Any, **_kwargs: Any) -> None:
            raise RuntimeError("FATAL: password authentication failed for user=postgres secret=TOPSECRET123")

    def override_db_caida() -> Generator[_SessionCaida, None, None]:
        yield _SessionCaida()

    app.dependency_overrides[get_db] = override_db_caida
    try:
        with TestClient(app) as test_client:
            response = test_client.get("/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "error"
    assert data["database"] == "disconnected"
    assert data["error"]["codigo"] == "MD-CORE-002"
    assert data["error"]["mensaje"] == "El servicio no puede conectarse con la base de datos en este momento."
    assert data["error"]["request_id"] == response.headers.get("X-Request-ID")

    cuerpo_texto = response.text
    assert "TOPSECRET123" not in cuerpo_texto
    assert "Traceback" not in cuerpo_texto
    assert "FATAL" not in cuerpo_texto


def test_cors_origen_permitido_y_bloqueado() -> None:
    """CORSMiddleware permite los orígenes de CORS_ORIGINS y no habilita orígenes no autorizados."""
    origen_permitido = get_settings().cors_origins_list[0]

    with TestClient(app) as test_client:
        ok_resp = test_client.options(
            "/health",
            headers={
                "Origin": origen_permitido,
                "Access-Control-Request-Method": "GET",
            },
        )
        blocked_resp = test_client.options(
            "/health",
            headers={
                "Origin": "https://origen-no-autorizado.invalid",
                "Access-Control-Request-Method": "GET",
            },
        )

    assert ok_resp.status_code == 200
    assert ok_resp.headers.get("access-control-allow-origin") == origen_permitido
    assert "access-control-allow-origin" not in blocked_resp.headers


def test_validation_error_retorna_md_core_001_sanitizado() -> None:
    """Errores de validación Pydantic en el router retornan 422 con formato MD-CORE-001."""
    with TestClient(app) as test_client:
        response = test_client.post("/productos", json={"sku": ""})

    assert response.status_code == 422
    data = response.json()
    assert data["error"]["codigo"] == "MD-CORE-001"
    assert data["error"]["mensaje"] == "Algunos datos ingresados no son válidos. Revisá los campos marcados."
    assert data["error"]["request_id"] == response.headers.get("X-Request-ID")
    assert isinstance(data["error"]["campos"], list)
    assert len(data["error"]["campos"]) > 0
    assert "Traceback" not in response.text


def test_app_error_y_excepcion_no_controlada_owasp() -> None:
    """AppError retorna su código MD-XXXX-NNN y excepciones no controladas retornan 500 MD-CORE-003 sanitizado."""
    test_app = FastAPI()
    test_app.add_middleware(RequestIDMiddleware)
    registrar_exception_handlers(test_app)

    @test_app.get("/_dominio")
    def _ruta_dominio() -> None:
        raise AppError(
            codigo="MD-CORE-004",
            mensaje="El registro solicitado no existe o fue desactivado.",
            status_code=404,
        )

    @test_app.get("/_boom")
    def _ruta_boom() -> None:
        raise RuntimeError("SELECT * FROM usuarios WHERE password='secret_value'")

    with TestClient(test_app, raise_server_exceptions=False) as test_client:
        resp_dom = test_client.get("/_dominio")
        resp_500 = test_client.get("/_boom")

    assert resp_dom.status_code == 404
    assert resp_dom.json()["error"]["codigo"] == "MD-CORE-004"
    assert resp_dom.json()["error"]["mensaje"] == "El registro solicitado no existe o fue desactivado."

    assert resp_500.status_code == 500
    data_500 = resp_500.json()
    assert data_500["error"]["codigo"] == "MD-CORE-003"
    assert data_500["error"]["mensaje"] == "Ocurrió un error inesperado al procesar la operación. Intentá nuevamente."
    assert data_500["error"]["request_id"]
    assert "secret_value" not in resp_500.text
    assert "SELECT *" not in resp_500.text
    assert "Traceback" not in resp_500.text
