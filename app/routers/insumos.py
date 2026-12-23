from decimal import Decimal

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.insumo import (
    HistorialPrecioInsumoResponse,
    ImpactoPrecioInsumoResponse,
    InsumoCreate,
    InsumoResponse,
    InsumoUpdate,
)
from app.schemas.staging import (
    StagingLoteCreate,
    StagingProcesarResponse,
    StagingResumenResponse,
)
from app.services.costeo_service import CosteoService
from app.services.insumo_service import InsumoService
from app.services.staging_service import StagingService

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
    "/staging",
    response_model=StagingResumenResponse,
    status_code=status.HTTP_200_OK,
    summary="Auditar lote actual en staging_precios_proveedor",
)
def obtener_resumen_staging(
    db: Session = Depends(get_db),
) -> StagingResumenResponse:
    """Devuelve el resumen de filas válidas y observadas cargadas en staging."""
    service = StagingService(db)
    return service.obtener_resumen_actual()


@router.post(
    "/staging",
    response_model=StagingResumenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingestar filas crudas de lista de precios en staging_precios_proveedor",
    responses={
        422: {"description": "Payload vacío o longitudes fuera de límite (MD-CORE-001)"},
    },
)
def ingestar_staging_precios(
    datos: StagingLoteCreate,
    db: Session = Depends(get_db),
) -> StagingResumenResponse:
    """Guarda filas crudas en VARCHAR y retorna detalle de válidas y observadas."""
    service = StagingService(db)
    return service.ingestar_lote(datos)


@router.post(
    "/staging/validar",
    response_model=StagingResumenResponse,
    status_code=status.HTTP_200_OK,
    summary="Validar lote actual en staging previo al UPSERT",
    responses={
        400: {
            "description": "Existen filas observadas/precios inválidos en staging (MD-INSU-004)"
        },
    },
)
def validar_lote_staging(
    db: Session = Depends(get_db),
) -> StagingResumenResponse:
    """Valida el lote en staging; retorna 400 MD-INSU-004 si hay filas inválidas sin tocar insumos."""
    service = StagingService(db)
    return service.validar_lote_actual()


@router.post(
    "/staging/procesar",
    response_model=StagingProcesarResponse,
    status_code=status.HTTP_200_OK,
    summary="Procesar lote staging mediante UPSERT ACID y registrar historial de precios",
    responses={
        400: {
            "description": "Existen filas observadas/precios inválidos en staging (MD-INSU-004)"
        },
    },
)
def procesar_lote_staging(
    db: Session = Depends(get_db),
) -> StagingProcesarResponse:
    """Ejecuta INSERT ... ON CONFLICT (external_id) DO UPDATE, registra historial y limpia staging."""
    service = StagingService(db)
    return service.procesar_lote()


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


@router.get(
    "/{insumo_id}/productos-afectados",
    response_model=ImpactoPrecioInsumoResponse,
    status_code=status.HTTP_200_OK,
    summary="Previsualizar impacto de un nuevo costo de insumo en productos y márgenes",
    responses={
        404: {"description": "Insumo no encontrado o desactivado (MD-CORE-004)"},
        422: {"description": "Nuevo costo negativo (MD-INSU-003) o formato inválido"},
    },
)
def previsualizar_productos_afectados(
    insumo_id: int = Path(..., gt=0, description="ID del insumo activo"),
    nuevo_costo: Decimal = Query(
        ..., description="Nuevo costo de reposición proyectado (>= 0 en Decimal)"
    ),
    db: Session = Depends(get_db),
) -> ImpactoPrecioInsumoResponse:
    """Devuelve costo actual, proyectado y margen proyectado por producto sin persistir."""
    service = CosteoService(db)
    return service.previsualizar_impacto_insumo(insumo_id, nuevo_costo)
