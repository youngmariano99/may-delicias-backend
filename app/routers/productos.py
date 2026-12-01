from fastapi import APIRouter, Depends, HTTPException, Path, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.producto import ProductoCreate, ProductoResponse, ProductoUpdate
from app.services.producto_service import (
    ConflictoNegocioError,
    ProductoService,
    RecursoNoEncontradoError,
)

router = APIRouter(prefix="/productos", tags=["Productos"])


@router.get(
    "",
    response_model=list[ProductoResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar todos los productos activos",
)
def listar_productos(db: Session = Depends(get_db)) -> list[ProductoResponse]:
    """Devuelve todos los productos e insumos activos (no eliminados)."""
    service = ProductoService(db)
    return service.listar_productos()


@router.get(
    "/{producto_id}",
    response_model=ProductoResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener un producto activo por ID",
    responses={404: {"description": "Producto no encontrado"}},
)
def obtener_producto(
    producto_id: int = Path(..., gt=0, description="ID del producto"),
    db: Session = Depends(get_db),
) -> ProductoResponse:
    """Busca un producto activo por su identificador único."""
    service = ProductoService(db)
    try:
        return service.obtener_producto(producto_id)
    except RecursoNoEncontradoError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "",
    response_model=ProductoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear un nuevo producto o insumo",
    responses={
        404: {"description": "Categoría asociada no encontrada o inactiva"},
        409: {"description": "Conflicto por SKU duplicado"},
    },
)
def crear_producto(
    datos: ProductoCreate,
    db: Session = Depends(get_db),
) -> ProductoResponse:
    """Registra un nuevo producto validando existencia de categoría y unicidad de SKU."""
    service = ProductoService(db)
    try:
        return service.crear_producto(datos)
    except RecursoNoEncontradoError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConflictoNegocioError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.patch(
    "/{producto_id}",
    response_model=ProductoResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar parcialmente un producto activo",
    responses={
        404: {"description": "Producto o categoría no encontrada"},
        409: {"description": "Conflicto por SKU duplicado"},
    },
)
def actualizar_producto(
    datos: ProductoUpdate,
    producto_id: int = Path(..., gt=0, description="ID del producto"),
    db: Session = Depends(get_db),
) -> ProductoResponse:
    """Modifica únicamente los campos enviados de un producto existente."""
    service = ProductoService(db)
    try:
        return service.actualizar_producto(producto_id, datos)
    except RecursoNoEncontradoError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConflictoNegocioError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.delete(
    "/{producto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Eliminar lógicamente un producto (soft delete)",
    responses={404: {"description": "Producto no encontrado"}},
)
def eliminar_producto(
    producto_id: int = Path(..., gt=0, description="ID del producto"),
    db: Session = Depends(get_db),
) -> Response:
    """Aplica baja lógica (soft delete) estableciendo eliminado_en."""
    service = ProductoService(db)
    try:
        service.eliminar_producto(producto_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except RecursoNoEncontradoError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
