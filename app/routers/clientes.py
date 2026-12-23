from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.cliente import ClienteCreate, ClienteResponse, ClienteUpdate
from app.services.cliente_service import ClienteService

router = APIRouter(prefix="/clientes", tags=["Clientes"])


@router.get(
    "",
    response_model=list[ClienteResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar y buscar clientes activos por nombre o WhatsApp",
)
def listar_clientes(
    q: str | None = Query(
        default=None,
        max_length=150,
        description="Búsqueda parcial insensible a mayúsculas por nombre o WhatsApp",
    ),
    skip: int = Query(default=0, ge=0, description="Desplazamiento para paginación"),
    limit: int = Query(
        default=50, ge=1, le=200, description="Cantidad máxima de clientes a retornar"
    ),
    db: Session = Depends(get_db),
) -> list[ClienteResponse]:
    """Devuelve el listado de clientes activos filtrando opcionalmente por nombre o whatsapp."""
    service = ClienteService(db)
    return service.listar_clientes(q=q, skip=skip, limit=limit)


@router.get(
    "/{cliente_id}",
    response_model=ClienteResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener un cliente activo por ID",
    responses={404: {"description": "Cliente no encontrado o desactivado (MD-CLIC-001)"}},
)
def obtener_cliente(
    cliente_id: int = Path(..., gt=0, description="ID del cliente"),
    db: Session = Depends(get_db),
) -> ClienteResponse:
    """Busca un cliente activo por su identificador único."""
    service = ClienteService(db)
    return service.obtener_cliente(cliente_id)


@router.post(
    "",
    response_model=ClienteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar un nuevo cliente frecuente",
)
def crear_cliente(
    datos: ClienteCreate,
    db: Session = Depends(get_db),
) -> ClienteResponse:
    """Crea un cliente frecuente con su WhatsApp y notas de entrega opcionales."""
    service = ClienteService(db)
    return service.crear_cliente(datos)


@router.patch(
    "/{cliente_id}",
    response_model=ClienteResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar parcialmente un cliente activo",
    responses={404: {"description": "Cliente no encontrado o desactivado (MD-CLIC-001)"}},
)
def actualizar_cliente(
    datos: ClienteUpdate,
    cliente_id: int = Path(..., gt=0, description="ID del cliente"),
    db: Session = Depends(get_db),
) -> ClienteResponse:
    """Modifica los campos enviados de un cliente activo."""
    service = ClienteService(db)
    return service.actualizar_cliente(cliente_id, datos)


@router.delete(
    "/{cliente_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Desactivar un cliente (soft delete sin afectar ventas históricas)",
    responses={404: {"description": "Cliente no encontrado o desactivado (MD-CLIC-001)"}},
)
def eliminar_cliente(
    cliente_id: int = Path(..., gt=0, description="ID del cliente"),
    db: Session = Depends(get_db),
) -> Response:
    """Aplica baja lógica estableciendo eliminado_en sin borrar ventas históricas."""
    service = ClienteService(db)
    service.eliminar_cliente(cliente_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
