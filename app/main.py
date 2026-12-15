from typing import Any
from fastapi import Depends, FastAPI, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.logging import logger, setup_logging
from app.core.middleware import RequestIDMiddleware
from app.routers.productos import router as productos_router
from app.routers.ventas import router as ventas_router

settings = get_settings()
setup_logging(
    level=settings.LOG_LEVEL,
    log_file=settings.LOG_FILE,
    max_bytes=settings.LOG_MAX_BYTES,
    backup_count=settings.LOG_BACKUP_COUNT,
)

app = FastAPI(
    title=settings.APP_NAME,
    description="Sistema de gestión gastronómica para May Delicias (Stock, Recetas, Ventas y Costos)",
    version="0.1.0",
    docs_url="/docs" if settings.APP_ENV != "production" else None,
    redoc_url="/redoc" if settings.APP_ENV != "production" else None,
)

app.add_middleware(RequestIDMiddleware)
app.include_router(productos_router)
app.include_router(ventas_router)


@app.get(
    "/health",
    summary="Verificación de estado de la API y conexión a Base de Datos",
    response_model=dict[str, Any],
    responses={
        200: {"description": "Servicio saludable y conectado a la base de datos"},
        503: {"description": "Servicio no disponible o sin conexión a la base de datos"},
    },
)
def health_check(db: Session = Depends(get_db)) -> JSONResponse:
    """Verifica la conectividad activa contra PostgreSQL ejecutando 'SELECT 1'."""
    try:
        # Validación de conexión real y activa
        db.execute(text("SELECT 1"))
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "ok",
                "database": "connected",
                "app_env": settings.APP_ENV,
            },
        )
    except Exception as exc:
        logger.error("Health check falló al intentar conectar con PostgreSQL: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "error",
                "database": "disconnected",
                "detail": "No se pudo establecer conexión con la base de datos",
            },
        )
