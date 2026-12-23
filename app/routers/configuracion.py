from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.configuracion import (
    ConfiguracionMarcaResponse,
    ConfiguracionMarcaUpdate,
)
from app.services.configuracion_service import ConfiguracionService

router = APIRouter(prefix="/configuracion", tags=["Configuración"])


@router.get(
    "/marca",
    response_model=ConfiguracionMarcaResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener la configuración de marca y horarios de atención (registro único id=1)",
    responses={404: {"description": "Configuración no inicializada (MD-CORE-004)"}},
)
def obtener_configuracion_marca(
    db: Session = Depends(get_db),
) -> ConfiguracionMarcaResponse:
    """Devuelve nombre_negocio, logo_url y horarios en JSONB de la fila única id=1."""
    service = ConfiguracionService(db)
    return service.obtener_marca()


@router.patch(
    "/marca",
    response_model=ConfiguracionMarcaResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar la identidad de marca y/o horarios de atención (siempre sobre id=1)",
    responses={
        404: {"description": "Configuración no inicializada (MD-CORE-004)"},
        422: {"description": "Formato de horarios inválido (MD-CONF-002) o campo prohibido"},
    },
)
def actualizar_configuracion_marca(
    datos: ConfiguracionMarcaUpdate,
    db: Session = Depends(get_db),
) -> ConfiguracionMarcaResponse:
    """Actualiza el registro único id=1 validando apertura < cierre en horarios JSONB."""
    service = ConfiguracionService(db)
    return service.actualizar_marca(datos)
