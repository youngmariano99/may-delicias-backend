from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.plantilla_whatsapp import (
    EventoPlantilla,
    PlantillaRenderRequest,
    PlantillaRenderResponse,
    PlantillaWhatsappCreate,
    PlantillaWhatsappResponse,
    PlantillaWhatsappUpdate,
)
from app.services.plantilla_whatsapp_service import PlantillaWhatsappService

router = APIRouter(prefix="/plantillas-whatsapp", tags=["Plantillas WhatsApp"])


@router.get(
    "",
    response_model=list[PlantillaWhatsappResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar plantillas de WhatsApp activas",
)
def listar_plantillas_whatsapp(
    evento: EventoPlantilla | None = Query(
        default=None, description="Filtrar plantillas por evento"
    ),
    db: Session = Depends(get_db),
) -> list[PlantillaWhatsappResponse]:
    """Devuelve las plantillas activas (eliminado_en IS NULL)."""
    service = PlantillaWhatsappService(db)
    return service.listar_plantillas(evento=evento)


@router.get(
    "/{plantilla_id}",
    response_model=PlantillaWhatsappResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener una plantilla activa por ID",
    responses={404: {"description": "Plantilla no encontrada o desactivada (MD-CORE-004)"}},
)
def obtener_plantilla_whatsapp(
    plantilla_id: int = Path(..., gt=0, description="ID de la plantilla"),
    db: Session = Depends(get_db),
) -> PlantillaWhatsappResponse:
    """Busca una plantilla de WhatsApp activa por ID."""
    service = PlantillaWhatsappService(db)
    return service.obtener_plantilla(plantilla_id)


@router.post(
    "",
    response_model=PlantillaWhatsappResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear una nueva plantilla de WhatsApp",
    responses={
        409: {"description": "Ya existe una plantilla con ese nombre (MD-CONF-001)"},
    },
)
def crear_plantilla_whatsapp(
    datos: PlantillaWhatsappCreate,
    db: Session = Depends(get_db),
) -> PlantillaWhatsappResponse:
    """Registra una plantilla preestablecida validando nombre único."""
    service = PlantillaWhatsappService(db)
    return service.crear_plantilla(datos)


@router.patch(
    "/{plantilla_id}",
    response_model=PlantillaWhatsappResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar parcialmente una plantilla activa",
    responses={
        404: {"description": "Plantilla no encontrada o desactivada (MD-CORE-004)"},
        409: {"description": "Nombre de plantilla duplicado (MD-CONF-001)"},
    },
)
def actualizar_plantilla_whatsapp(
    datos: PlantillaWhatsappUpdate,
    plantilla_id: int = Path(..., gt=0, description="ID de la plantilla"),
    db: Session = Depends(get_db),
) -> PlantillaWhatsappResponse:
    """Modifica los campos enviados de una plantilla activa."""
    service = PlantillaWhatsappService(db)
    return service.actualizar_plantilla(plantilla_id, datos)


@router.delete(
    "/{plantilla_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Desactivar una plantilla de WhatsApp (soft delete)",
    responses={404: {"description": "Plantilla no encontrada o desactivada (MD-CORE-004)"}},
)
def eliminar_plantilla_whatsapp(
    plantilla_id: int = Path(..., gt=0, description="ID de la plantilla"),
    db: Session = Depends(get_db),
) -> Response:
    """Aplica borrado lógico (eliminado_en) sin borrar físicamente el registro."""
    service = PlantillaWhatsappService(db)
    service.eliminar_plantilla(plantilla_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{plantilla_id}/renderizar",
    response_model=PlantillaRenderResponse,
    status_code=status.HTTP_200_OK,
    summary="Renderizar variables {cliente}, {detalle} y {total} y generar enlace wa.me",
    responses={
        404: {"description": "Plantilla o venta no encontrada (MD-CORE-004)"},
    },
)
def renderizar_plantilla_whatsapp(
    datos: PlantillaRenderRequest,
    plantilla_id: int = Path(..., gt=0, description="ID de la plantilla activa"),
    db: Session = Depends(get_db),
) -> PlantillaRenderResponse:
    """Interpola placeholders con datos del pedido y retorna texto listo para copiar y URL wa.me."""
    service = PlantillaWhatsappService(db)
    return service.renderizar_plantilla(plantilla_id, datos)
