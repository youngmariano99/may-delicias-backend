from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import AppError
from app.schemas.stock import MovimientoStockCreate, MovimientoStockResponse
from app.services.stock_service import StockService

router = APIRouter(tags=["Stock y Kardex"])


@router.get(
    "/productos/{producto_id}/stock-movimientos",
    response_model=list[MovimientoStockResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar historial inmutable de movimientos de stock de un producto",
    responses={404: {"description": "Producto no encontrado o desactivado (MD-CORE-004)"}},
)
def listar_movimientos_stock_producto(
    producto_id: int = Path(..., gt=0, description="ID del producto activo"),
    db: Session = Depends(get_db),
) -> list[MovimientoStockResponse]:
    """Retorna el kardex inmutable del producto ordenado por creado_en DESC."""
    service = StockService(db)
    return service.listar_movimientos_producto(producto_id)


@router.post(
    "/stock/movimientos",
    response_model=MovimientoStockResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar entrada o ajuste manual de stock en transacción ACID",
    responses={
        400: {
            "description": "El ajuste dejaría stock_actual negativo (MD-STCK-002)"
        },
        404: {"description": "Producto no encontrado o desactivado (MD-CORE-004)"},
        422: {
            "description": "Cantidad igual a cero (MD-STCK-001) o tipo/signo inválido"
        },
    },
)
def registrar_movimiento_stock(
    datos: MovimientoStockCreate,
    db: Session = Depends(get_db),
) -> MovimientoStockResponse:
    """Actualiza productos.stock_actual e inserta el movimiento de kardex en una sola transacción ACID."""
    service = StockService(db)
    return service.registrar_movimiento(datos)


@router.delete(
    "/stock/movimientos/{movimiento_id}",
    include_in_schema=False,
)
def rechazar_borrado_kardex(
    movimiento_id: int = Path(..., gt=0),
) -> None:
    """Rechaza explícitamente borrados del kardex con 405 MD-STCK-003 (Append-Only)."""
    raise AppError(
        codigo="MD-STCK-003",
        mensaje="El historial de movimientos de stock es inmutable y no puede borrarse.",
        status_code=status.HTTP_405_METHOD_NOT_ALLOWED,
    )
