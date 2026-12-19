from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.producto import ProductoCreate, ProductoResponse, ProductoUpdate
from app.services.producto_service import ProductoService

router = APIRouter(prefix="/productos", tags=["Productos"])


@router.get(
    "",
    response_model=list[ProductoResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar todos los productos activos",
)
def listar_productos(
    categoria_id: int | None = Query(
        default=None, gt=0, description="Filtrar productos por categoría activa"
    ),
    db: Session = Depends(get_db),
) -> list[ProductoResponse]:
    """Devuelve todos los productos activos (eliminado_en IS NULL)."""
    service = ProductoService(db)
    return service.listar_productos(categoria_id=categoria_id)


@router.get(
    "/{producto_id}",
    response_model=ProductoResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener un producto activo por ID",
    responses={404: {"description": "Producto no encontrado o desactivado (MD-CORE-004)"}},
)
def obtener_producto(
    producto_id: int = Path(..., gt=0, description="ID del producto"),
    db: Session = Depends(get_db),
) -> ProductoResponse:
    """Busca un producto activo por su identificador único."""
    service = ProductoService(db)
    return service.obtener_producto(producto_id)


@router.post(
    "",
    response_model=ProductoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear un nuevo producto (alta rápida sin receta obligatoria)",
    responses={
        404: {"description": "Categoría asociada no encontrada o desactivada (MD-PROD-002)"},
        409: {"description": "Conflicto por SKU duplicado (MD-PROD-001)"},
    },
)
def crear_producto(
    datos: ProductoCreate,
    db: Session = Depends(get_db),
) -> ProductoResponse:
    """Registra un nuevo producto validando categoría activa y unicidad de SKU."""
    service = ProductoService(db)
    return service.crear_producto(datos)


@router.patch(
    "/{producto_id}",
    response_model=ProductoResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar parcialmente un producto activo",
    responses={
        404: {"description": "Producto (MD-CORE-004) o categoría (MD-PROD-002) no encontrada"},
        409: {"description": "Conflicto por SKU duplicado (MD-PROD-001)"},
    },
)
def actualizar_producto(
    datos: ProductoUpdate,
    producto_id: int = Path(..., gt=0, description="ID del producto"),
    db: Session = Depends(get_db),
) -> ProductoResponse:
    """Modifica únicamente los campos enviados de un producto existente."""
    service = ProductoService(db)
    return service.actualizar_producto(producto_id, datos)


@router.delete(
    "/{producto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Eliminar lógicamente un producto (soft delete)",
    responses={404: {"description": "Producto no encontrado o desactivado (MD-CORE-004)"}},
)
def eliminar_producto(
    producto_id: int = Path(..., gt=0, description="ID del producto"),
    db: Session = Depends(get_db),
) -> Response:
    """Aplica baja lógica (soft delete) estableciendo eliminado_en."""
    service = ProductoService(db)
    service.eliminar_producto(producto_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
