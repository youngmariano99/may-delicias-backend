from fastapi import APIRouter, Depends, Path, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.categoria import (
    CategoriaCreate,
    CategoriaResponse,
    CategoriaUpdate,
)
from app.services.categoria_service import CategoriaService

router = APIRouter(prefix="/categorias", tags=["Categorías"])


@router.get(
    "",
    response_model=list[CategoriaResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar todas las categorías activas",
)
def listar_categorias(db: Session = Depends(get_db)) -> list[CategoriaResponse]:
    """Devuelve las categorías activas de productos (eliminado_en IS NULL)."""
    service = CategoriaService(db)
    return service.listar_categorias()


@router.get(
    "/{categoria_id}",
    response_model=CategoriaResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener una categoría activa por ID",
    responses={404: {"description": "Categoría no encontrada o desactivada (MD-CORE-004)"}},
)
def obtener_categoria(
    categoria_id: int = Path(..., gt=0, description="ID de la categoría"),
    db: Session = Depends(get_db),
) -> CategoriaResponse:
    """Busca una categoría activa por su identificador único."""
    service = CategoriaService(db)
    return service.obtener_categoria(categoria_id)


@router.post(
    "",
    response_model=CategoriaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear una nueva categoría (soporta alta inline en productos)",
    responses={409: {"description": "Nombre de categoría duplicado (MD-PROD-003)"}},
)
def crear_categoria(
    datos: CategoriaCreate,
    db: Session = Depends(get_db),
) -> CategoriaResponse:
    """Registra una nueva categoría validando unicidad de nombre."""
    service = CategoriaService(db)
    return service.crear_categoria(datos)


@router.patch(
    "/{categoria_id}",
    response_model=CategoriaResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar parcialmente una categoría activa",
    responses={
        404: {"description": "Categoría no encontrada o desactivada (MD-CORE-004)"},
        409: {"description": "Nombre de categoría duplicado (MD-PROD-003)"},
    },
)
def actualizar_categoria(
    datos: CategoriaUpdate,
    categoria_id: int = Path(..., gt=0, description="ID de la categoría"),
    db: Session = Depends(get_db),
) -> CategoriaResponse:
    """Actualiza el nombre de una categoría activa."""
    service = CategoriaService(db)
    return service.actualizar_categoria(categoria_id, datos)


@router.delete(
    "/{categoria_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Desactivar una categoría sin productos activos (soft delete)",
    responses={
        404: {"description": "Categoría no encontrada o desactivada (MD-CORE-004)"},
        409: {"description": "Categoría con productos activos asociados (MD-PROD-004)"},
    },
)
def eliminar_categoria(
    categoria_id: int = Path(..., gt=0, description="ID de la categoría"),
    db: Session = Depends(get_db),
) -> Response:
    """Aplica borrado lógico bloqueando la operación si existen productos activos asociados."""
    service = CategoriaService(db)
    service.eliminar_categoria(categoria_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
