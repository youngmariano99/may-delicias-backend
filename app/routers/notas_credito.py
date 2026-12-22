from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.nota_credito import NotaCreditoCreate, NotaCreditoResponse
from app.services.nota_credito_service import NotaCreditoService

router = APIRouter(prefix="/notas-credito", tags=["Notas de Crédito"])


@router.get(
    "",
    response_model=list[NotaCreditoResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar notas de crédito emitidas",
)
def listar_notas_credito(
    venta_id: int | None = Query(
        default=None, gt=0, description="Filtrar notas de crédito por ID de venta"
    ),
    db: Session = Depends(get_db),
) -> list[NotaCreditoResponse]:
    """Devuelve las notas de crédito ordenadas cronológicamente (creado_en DESC)."""
    service = NotaCreditoService(db)
    return service.listar_notas_credito(venta_id=venta_id)


@router.get(
    "/{nota_id}",
    response_model=NotaCreditoResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener una nota de crédito por ID",
    responses={404: {"description": "Nota de crédito no encontrada (MD-CORE-004)"}},
)
def obtener_nota_credito(
    nota_id: int = Path(..., gt=0, description="ID de la nota de crédito"),
    db: Session = Depends(get_db),
) -> NotaCreditoResponse:
    """Busca una nota de crédito inmutable por su identificador único."""
    service = NotaCreditoService(db)
    return service.obtener_nota_credito(nota_id)


@router.post(
    "",
    response_model=NotaCreditoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Emitir una nota de crédito inmutable (Append-Only) validando saldo disponible",
    responses={
        400: {
            "description": "El monto supera el saldo disponible de la venta (MD-VENT-006)"
        },
        404: {"description": "Venta asociada no encontrada (MD-CORE-004)"},
    },
)
def emitir_nota_credito(
    datos: NotaCreditoCreate,
    db: Session = Depends(get_db),
) -> NotaCreditoResponse:
    """Registra una anulación parcial o total sin modificar ni borrar la venta original."""
    service = NotaCreditoService(db)
    return service.emitir_nota_credito(datos)
