from fastapi import APIRouter, Depends, Path, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.receta import (
    RecetaInsumoCreate,
    RecetaInsumoResponse,
    RecetaInsumoUpdate,
)
from app.services.receta_service import RecetaService

router = APIRouter(prefix="/productos/{producto_id}/receta", tags=["Recetas"])


@router.get(
    "",
    response_model=list[RecetaInsumoResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar los insumos de la receta de un producto",
    responses={404: {"description": "Producto no encontrado o desactivado (MD-CORE-004)"}},
)
def listar_receta_producto(
    producto_id: int = Path(..., gt=0, description="ID del producto activo"),
    db: Session = Depends(get_db),
) -> list[RecetaInsumoResponse]:
    """Devuelve los insumos vinculados al producto indicando nivel 1 o 2."""
    service = RecetaService(db)
    return service.listar_receta(producto_id)


@router.post(
    "",
    response_model=RecetaInsumoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Vincular un insumo a la receta de un producto (Nivel 1 o Nivel 2)",
    responses={
        404: {"description": "Producto o insumo no encontrado o desactivado (MD-CORE-004)"},
        409: {"description": "El insumo ya forma parte de la receta (MD-PROD-005)"},
        422: {"description": "Merma fuera de rango [0, 100) (MD-PROD-006) o dato inválido"},
    },
)
def agregar_insumo_receta(
    datos: RecetaInsumoCreate,
    producto_id: int = Path(..., gt=0, description="ID del producto activo"),
    db: Session = Depends(get_db),
) -> RecetaInsumoResponse:
    """Agrega un insumo a la receta permitiendo cantidad_tanda=None (Nivel 1)."""
    service = RecetaService(db)
    return service.agregar_insumo(producto_id, datos)


@router.patch(
    "/{insumo_id}",
    response_model=RecetaInsumoResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar cantidad_tanda y/o merma_pct de un insumo en la receta",
    responses={
        404: {"description": "Producto o vínculo de receta inexistente (MD-CORE-004)"},
        422: {"description": "Merma fuera de rango [0, 100) (MD-PROD-006) o dato inválido"},
    },
)
def actualizar_insumo_receta(
    datos: RecetaInsumoUpdate,
    producto_id: int = Path(..., gt=0, description="ID del producto activo"),
    insumo_id: int = Path(..., gt=0, description="ID del insumo vinculado"),
    db: Session = Depends(get_db),
) -> RecetaInsumoResponse:
    """Permite evolucionar un renglón de Nivel 1 a Nivel 2 completando cantidad y merma."""
    service = RecetaService(db)
    return service.actualizar_insumo(producto_id, insumo_id, datos)


@router.delete(
    "/{insumo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Quitar un insumo de la receta de un producto",
    responses={
        404: {"description": "Producto o vínculo de receta inexistente (MD-CORE-004)"},
    },
)
def eliminar_insumo_receta(
    producto_id: int = Path(..., gt=0, description="ID del producto activo"),
    insumo_id: int = Path(..., gt=0, description="ID del insumo vinculado"),
    db: Session = Depends(get_db),
) -> Response:
    """Elimina la asociación producto-insumo de receta_insumos."""
    service = RecetaService(db)
    service.eliminar_insumo(producto_id, insumo_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
