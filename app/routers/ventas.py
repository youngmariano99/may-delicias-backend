from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.venta import VentaCreate, VentaResponse
from app.services.venta_service import VentaService

router = APIRouter(prefix="/ventas", tags=["Ventas"])


@router.post(
    "",
    response_model=VentaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar un pedido/venta ACID con congelamiento de precio/costo y TICKET_X",
    responses={
        400: {
            "description": (
                "Ítems inválidos (MD-VENT-002), stock insuficiente (MD-VENT-003) "
                "o seña mayor al total (MD-VENT-004)"
            )
        },
        404: {
            "description": "Cliente (MD-CLIC-001) o producto (MD-CORE-004) inexistente/desactivado"
        },
        409: {"description": "Clave de idempotencia duplicada (MD-VENT-001)"},
        422: {"description": "Medio de pago no reconocido (MD-CLIC-003) o validación inválida"},
    },
)
def crear_venta(
    datos: VentaCreate,
    db: Session = Depends(get_db),
) -> VentaResponse:
    """Registra una venta congelando precio_unitario y costo_unitario y descontando stock si controla_stock=True."""
    service = VentaService(db)
    return service.crear_venta(datos)


@router.get(
    "/{venta_id}",
    response_model=VentaResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener una venta por ID con su detalle de ítems",
    responses={404: {"description": "Venta no encontrada (MD-CORE-004)"}},
)
def obtener_venta(
    venta_id: int = Path(..., gt=0, description="ID de la venta"),
    db: Session = Depends(get_db),
) -> VentaResponse:
    """Devuelve la cabecera y el detalle congelado de una venta registrada."""
    service = VentaService(db)
    return service.obtener_venta(venta_id)
