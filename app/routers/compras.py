from datetime import date

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.compra import CompraCreate, CompraResponse
from app.services.compra_service import CompraService

router = APIRouter(prefix="/compras", tags=["Compras"])


@router.get(
    "",
    response_model=list[CompraResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar compras de insumos filtrables por rango de fechas y proveedor",
)
def listar_compras(
    fecha_desde: date | None = Query(
        default=None, description="Fecha inicial inclusive (YYYY-MM-DD)"
    ),
    fecha_hasta: date | None = Query(
        default=None, description="Fecha final inclusive (YYYY-MM-DD)"
    ),
    proveedor_id: int | None = Query(
        default=None, gt=0, description="Filtrar por ID de proveedor"
    ),
    skip: int = Query(default=0, ge=0, description="Desplazamiento para paginación"),
    limit: int = Query(
        default=50, ge=1, le=200, description="Cantidad máxima de compras a retornar"
    ),
    db: Session = Depends(get_db),
) -> list[CompraResponse]:
    """Retorna el listado de egresos ordenados por fecha DESC."""
    service = CompraService(db)
    return service.listar_compras(
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        proveedor_id=proveedor_id,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{compra_id}",
    response_model=CompraResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener una compra registrada por ID",
    responses={404: {"description": "Compra no encontrada (MD-CORE-004)"}},
)
def obtener_compra(
    compra_id: int = Path(..., gt=0, description="ID de la compra"),
    db: Session = Depends(get_db),
) -> CompraResponse:
    """Devuelve el detalle de un egreso de compra registrado."""
    service = CompraService(db)
    return service.obtener_compra(compra_id)


@router.post(
    "",
    response_model=CompraResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar una compra de insumos con actualización opcional de precios",
    responses={
        404: {
            "description": "Proveedor inexistente/inactivo (MD-INSU-002) o insumo inexistente (MD-CORE-004)"
        },
        422: {
            "description": (
                "Monto <= 0 (MD-CLIC-002), medio de pago inválido (MD-CLIC-003) "
                "o precio de insumo negativo (MD-INSU-003)"
            )
        },
    },
)
def registrar_compra(
    datos: CompraCreate,
    db: Session = Depends(get_db),
) -> CompraResponse:
    """Registra un egreso Append-Only y, si se indica, actualiza insumos e historial con compra_id."""
    service = CompraService(db)
    return service.registrar_compra(datos)
