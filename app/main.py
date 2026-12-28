from typing import Any

from fastapi import Depends, FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.auth import requerir_autenticacion
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import construir_respuesta_error, registrar_exception_handlers
from app.core.logging import logger, request_id_ctx, setup_logging
from app.core.middleware import RequestIDMiddleware
from app.routers.categorias import router as categorias_router
from app.routers.clientes import router as clientes_router
from app.routers.compras import router as compras_router
from app.routers.configuracion import router as configuracion_router
from app.routers.insumos import router as insumos_router
from app.routers.notas_credito import router as notas_credito_router
from app.routers.plantillas_whatsapp import router as plantillas_whatsapp_router
from app.routers.productos import router as productos_router
from app.routers.proveedores import router as proveedores_router
from app.routers.recetas import router as recetas_router
from app.routers.reportes import router as reportes_router
from app.routers.stock import router as stock_router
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

# Orden de middlewares (LIFO en Starlette): CORSMiddleware queda más externo
# para garantizar headers CORS incluso en respuestas de error (401/422/500/503).
app.add_middleware(RequestIDMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    expose_headers=["X-Request-ID"],
)

registrar_exception_handlers(app)

_auth_deps = [Depends(requerir_autenticacion)]

app.include_router(categorias_router, dependencies=_auth_deps)
app.include_router(clientes_router, dependencies=_auth_deps)
app.include_router(compras_router, dependencies=_auth_deps)
app.include_router(configuracion_router, dependencies=_auth_deps)
app.include_router(insumos_router, dependencies=_auth_deps)
app.include_router(notas_credito_router, dependencies=_auth_deps)
app.include_router(plantillas_whatsapp_router, dependencies=_auth_deps)
app.include_router(productos_router, dependencies=_auth_deps)
app.include_router(proveedores_router, dependencies=_auth_deps)
app.include_router(recetas_router, dependencies=_auth_deps)
app.include_router(reportes_router, dependencies=_auth_deps)
app.include_router(stock_router, dependencies=_auth_deps)
app.include_router(ventas_router, dependencies=_auth_deps)


@app.get(
    "/health",
    summary="Verificación de estado de la API y conexión a Base de Datos",
    response_model=dict[str, Any],
    responses={
        200: {"description": "Servicio saludable y conectado a la base de datos"},
        503: {"description": "Servicio no disponible o sin conexión a la base de datos (MD-CORE-002)"},
    },
)
def health_check(request: Request, db: Session = Depends(get_db)) -> JSONResponse:
    """Verifica la conectividad activa contra PostgreSQL ejecutando 'SELECT 1'."""
    try:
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
        req_id = getattr(request.state, "request_id", None) or request_id_ctx.get()
        logger.error(
            "Health check falló al conectar con PostgreSQL (%s)", type(exc).__name__
        )
        return construir_respuesta_error(
            codigo="MD-CORE-002",
            mensaje="El servicio no puede conectarse con la base de datos en este momento.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            request_id=req_id,
            extra={"status": "error", "database": "disconnected"},
        )
