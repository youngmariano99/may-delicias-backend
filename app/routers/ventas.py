from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.venta import VentaCreate, VentaEstadoUpdate, VentaResponse
from app.services.venta_service import VentaService

router = APIRouter(prefix="/ventas", tags=["Ventas"])


@router.get(
    "",
    response_model=list[VentaResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar pedidos y ventas con filtros combinables (creado_en DESC)",
)
def listar_ventas(
    fecha_desde: date | None = Query(
        default=None, description="Fecha inicial inclusive (YYYY-MM-DD)"
    ),
    fecha_hasta: date | None = Query(
        default=None, description="Fecha final inclusive (YYYY-MM-DD)"
    ),
    estado_pedido: Literal["PENDIENTE", "ENTREGADO", "CANCELADO"] | None = Query(
        default=None, description="Filtrar por estado operativo del pedido"
    ),
    estado_pago: Literal["PENDIENTE", "SENA", "PAGADO"] | None = Query(
        default=None, description="Filtrar por estado financiero del pago"
    ),
    cliente_id: int | None = Query(
        default=None, gt=0, description="Filtrar por ID de cliente registrado"
    ),
    skip: int = Query(default=0, ge=0, description="Desplazamiento para paginación"),
    limit: int = Query(
        default=50, ge=1, le=200, description="Cantidad máxima de ventas a retornar"
    ),
    db: Session = Depends(get_db),
) -> list[VentaResponse]:
    """Devuelve el listado de ventas ordenadas por creado_en DESC según los filtros enviados."""
    service = VentaService(db)
    return service.listar_ventas(
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        estado_pedido=estado_pedido,
        estado_pago=estado_pago,
        cliente_id=cliente_id,
        skip=skip,
        limit=limit,
    )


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


@router.patch(
    "/{venta_id}/estado",
    response_model=VentaResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar estado operativo/pago de una venta sin alterar importes históricos",
    responses={
        400: {
            "description": (
                "Seña mayor al total (MD-VENT-004) o transición CANCELADO->ENTREGADO (MD-VENT-007)"
            )
        },
        404: {"description": "Venta no encontrada (MD-CORE-004)"},
        422: {"description": "Campo prohibido/inmutable o medio de pago inválido (MD-CLIC-003)"},
    },
)
def actualizar_estado_venta(
    datos: VentaEstadoUpdate,
    venta_id: int = Path(..., gt=0, description="ID de la venta"),
    db: Session = Depends(get_db),
) -> VentaResponse:
    """Modifica únicamente estado_pedido, estado_pago, medio_pago y monto_sena."""
    service = VentaService(db)
    return service.actualizar_estado_venta(venta_id, datos)
