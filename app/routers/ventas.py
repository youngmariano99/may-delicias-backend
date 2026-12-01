from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.venta import VentaCreate, VentaResponse
from app.services.producto_service import (
    ConflictoNegocioError,
    RecursoNoEncontradoError,
)
from app.services.venta_service import StockInsuficienteError, VentaService

router = APIRouter(prefix="/ventas", tags=["Ventas"])


@router.post(
    "",
    response_model=VentaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar una venta completa en transacción ACID",
    responses={
        400: {"description": "Stock insuficiente o producto inactivo"},
        404: {"description": "Cliente asociado no encontrado o inactivo"},
        409: {"description": "Conflicto por clave de idempotencia duplicada"},
    },
)
def crear_venta(
    datos: VentaCreate,
    db: Session = Depends(get_db),
) -> VentaResponse:
    """Registra una venta, desglosa IVA 21%, descuenta stock atómicamente y audita movimientos."""
    service = VentaService(db)
    try:
        return service.crear_venta(datos)
    except StockInsuficienteError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    except RecursoNoEncontradoError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except ConflictoNegocioError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc


@router.get(
    "/{venta_id}",
    response_model=VentaResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener una venta por ID con su detalle de ítems",
    responses={404: {"description": "Venta no encontrada"}},
)
def obtener_venta(
    venta_id: int = Path(..., gt=0, description="ID de la venta"),
    db: Session = Depends(get_db),
) -> VentaResponse:
    """Devuelve la cabecera fiscal y el detalle de ítems de una venta registrada."""
    service = VentaService(db)
    try:
        return service.obtener_venta(venta_id)
    except RecursoNoEncontradoError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
