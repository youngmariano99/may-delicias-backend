from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.insumo import (
    HistorialPrecioInsumoResponse,
    InsumoCreate,
    InsumoResponse,
    InsumoUpdate,
)
from app.services.insumo_service import InsumoService

router = APIRouter(prefix="/insumos", tags=["Insumos"])


@router.get(
    "",
    response_model=list[InsumoResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar todos los insumos activos",
)
def listar_insumos(
    proveedor_habitual_id: int | None = Query(
        default=None, gt=0, description="Filtrar por proveedor habitual"
    ),
    db: Session = Depends(get_db),
) -> list[InsumoResponse]:
    """Devuelve el listado de insumos activos (eliminado_en IS NULL)."""
    service = InsumoService(db)
    return service.listar_insumos(proveedor_habitual_id=proveedor_habitual_id)


@router.get(
    "/{insumo_id}",
    response_model=InsumoResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener un insumo activo por ID",
    responses={404: {"description": "Insumo no encontrado o desactivado (MD-CORE-004)"}},
)
def obtener_insumo(
    insumo_id: int = Path(..., gt=0, description="ID del insumo"),
    db: Session = Depends(get_db),
) -> InsumoResponse:
    """Busca un insumo activo por su identificador único."""
    service = InsumoService(db)
    return service.obtener_insumo(insumo_id)


@router.post(
    "",
    response_model=InsumoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear un nuevo insumo con registro automático de historial de precios",
    responses={
        404: {"description": "Proveedor habitual inexistente o inactivo (MD-INSU-002)"},
        409: {"description": "Identificador externo duplicado (MD-INSU-001)"},
        422: {"description": "Costo de reposición negativo (MD-INSU-003) o validación inválida"},
    },
)
def crear_insumo(
    datos: InsumoCreate,
    db: Session = Depends(get_db),
) -> InsumoResponse:
    """Registra un insumo e inserta su costo inicial en historial_precios_insumo (ACID)."""
    service = InsumoService(db)
    return service.crear_insumo(datos)


@router.patch(
    "/{insumo_id}",
    response_model=InsumoResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar un insumo y registrar historial si cambia su costo_reposicion",
    responses={
        404: {"description": "Insumo (MD-CORE-004) o proveedor (MD-INSU-002) no encontrado"},
        409: {"description": "Identificador externo duplicado (MD-INSU-001)"},
        422: {"description": "Costo de reposición negativo (MD-INSU-003)"},
    },
)
def actualizar_insumo(
    datos: InsumoUpdate,
    insumo_id: int = Path(..., gt=0, description="ID del insumo"),
    db: Session = Depends(get_db),
) -> InsumoResponse:
    """Modifica los campos enviados y registra la variación en historial_precios_insumo."""
    service = InsumoService(db)
    return service.actualizar_insumo(insumo_id, datos)


@router.delete(
    "/{insumo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Desactivar un insumo sin recetas activas (soft delete)",
    responses={
        404: {"description": "Insumo no encontrado o desactivado (MD-CORE-004)"},
        409: {"description": "Insumo vinculado a recetas activas (MD-INSU-005)"},
    },
)
def eliminar_insumo(
    insumo_id: int = Path(..., gt=0, description="ID del insumo"),
    db: Session = Depends(get_db),
) -> Response:
    """Aplica borrado lógico bloqueando la operación si existen recetas activas asociadas."""
    service = InsumoService(db)
    service.eliminar_insumo(insumo_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{insumo_id}/historial-precios",
    response_model=list[HistorialPrecioInsumoResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar historial cronológico de precios de un insumo",
    responses={404: {"description": "Insumo no encontrado o desactivado (MD-CORE-004)"}},
)
def listar_historial_precios_insumo(
    insumo_id: int = Path(..., gt=0, description="ID del insumo"),
    db: Session = Depends(get_db),
) -> list[HistorialPrecioInsumoResponse]:
    """Retorna la evolución cronológica descendente de precios del insumo."""
    service = InsumoService(db)
    return service.listar_historial_por_insumo(insumo_id)
