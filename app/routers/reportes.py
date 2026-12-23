from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.reportes import RankingProductosResponse, ResumenFinancieroResponse
from app.services.reportes_service import ReportesService

router = APIRouter(prefix="/reportes", tags=["Reportes"])


@router.get(
    "/resumen",
    response_model=ResumenFinancieroResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener resumen financiero consolidado por rango de fechas",
    responses={
        422: {"description": "Rango de fechas inválido (desde > hasta) (MD-CORE-001)"},
    },
)
def obtener_resumen_financiero(
    desde: date | None = Query(
        default=None, description="Fecha inicial inclusive (YYYY-MM-DD); por defecto hace 30 días"
    ),
    hasta: date | None = Query(
        default=None, description="Fecha final inclusive (YYYY-MM-DD); por defecto hoy"
    ),
    db: Session = Depends(get_db),
) -> ResumenFinancieroResponse:
    """Devuelve ventas cobradas netas, saldos pendientes, costo histórico congelado, compras y ganancia neta."""
    service = ReportesService(db)
    return service.obtener_resumen(desde=desde, hasta=hasta)


@router.get(
    "/ranking",
    response_model=RankingProductosResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener ranking de productos por margen o volumen en el período",
    responses={
        422: {"description": "Rango de fechas o parámetros inválidos (MD-CORE-001)"},
    },
)
def obtener_ranking_productos(
    desde: date | None = Query(
        default=None, description="Fecha inicial inclusive (YYYY-MM-DD); por defecto hace 30 días"
    ),
    hasta: date | None = Query(
        default=None, description="Fecha final inclusive (YYYY-MM-DD); por defecto hoy"
    ),
    ordenar_por: Literal["margen", "volumen"] = Query(
        default="margen", description="Criterio principal de ordenamiento"
    ),
    limit: int = Query(
        default=10, ge=1, le=100, description="Cantidad máxima de productos en el top"
    ),
    db: Session = Depends(get_db),
) -> RankingProductosResponse:
    """Retorna el top de productos calculado con precio_unitario y costo_unitario congelados."""
    service = ReportesService(db)
    return service.obtener_ranking(
        desde=desde,
        hasta=hasta,
        ordenar_por=ordenar_por,
        limit=limit,
    )
