from fastapi import APIRouter, Depends, Path, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.insumo import HistorialPrecioInsumoResponse
from app.schemas.proveedor import (
    ProveedorCreate,
    ProveedorResponse,
    ProveedorUpdate,
)
from app.services.insumo_service import InsumoService
from app.services.proveedor_service import ProveedorService

router = APIRouter(prefix="/proveedores", tags=["Proveedores"])


@router.get(
    "",
    response_model=list[ProveedorResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar todos los proveedores activos",
)
def listar_proveedores(db: Session = Depends(get_db)) -> list[ProveedorResponse]:
    """Devuelve el directorio de proveedores activos (eliminado_en IS NULL)."""
    service = ProveedorService(db)
    return service.listar_proveedores()


@router.get(
    "/{proveedor_id}",
    response_model=ProveedorResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener un proveedor activo por ID",
    responses={404: {"description": "Proveedor no encontrado o desactivado (MD-CORE-004)"}},
)
def obtener_proveedor(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    db: Session = Depends(get_db),
) -> ProveedorResponse:
    """Busca un proveedor activo por su identificador único."""
    service = ProveedorService(db)
    return service.obtener_proveedor(proveedor_id)


@router.post(
    "",
    response_model=ProveedorResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear un nuevo proveedor",
)
def crear_proveedor(
    datos: ProveedorCreate,
    db: Session = Depends(get_db),
) -> ProveedorResponse:
    """Registra un nuevo proveedor en el directorio de abastecimiento."""
    service = ProveedorService(db)
    return service.crear_proveedor(datos)


@router.patch(
    "/{proveedor_id}",
    response_model=ProveedorResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar parcialmente un proveedor activo",
    responses={404: {"description": "Proveedor no encontrado o desactivado (MD-CORE-004)"}},
)
def actualizar_proveedor(
    datos: ProveedorUpdate,
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    db: Session = Depends(get_db),
) -> ProveedorResponse:
    """Actualiza los campos enviados de un proveedor activo."""
    service = ProveedorService(db)
    return service.actualizar_proveedor(proveedor_id, datos)


@router.delete(
    "/{proveedor_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Desactivar un proveedor (soft delete)",
    responses={404: {"description": "Proveedor no encontrado o desactivado (MD-CORE-004)"}},
)
def eliminar_proveedor(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    db: Session = Depends(get_db),
) -> Response:
    """Aplica borrado lógico (eliminado_en) sin eliminar físicamente el registro."""
    service = ProveedorService(db)
    service.eliminar_proveedor(proveedor_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{proveedor_id}/historial-precios",
    response_model=list[HistorialPrecioInsumoResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar historial cronológico de precios de insumos de un proveedor",
    responses={404: {"description": "Proveedor no encontrado o desactivado (MD-CORE-004)"}},
)
def listar_historial_precios_proveedor(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    db: Session = Depends(get_db),
) -> list[HistorialPrecioInsumoResponse]:
    """Retorna el historial cronológico descendente de precios asociados al proveedor."""
    service = InsumoService(db)
    return service.listar_historial_por_proveedor(proveedor_id)
