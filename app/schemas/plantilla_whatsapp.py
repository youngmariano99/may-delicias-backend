from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

EventoPlantilla = Literal["CONFIRMACION", "LISTO", "SENA", "OTRO"]


class PlantillaWhatsappCreate(BaseModel):
    """DTO de entrada para crear una plantilla de WhatsApp con placeholders."""

    nombre: str = Field(
        min_length=1,
        max_length=100,
        description="Nombre único de la plantilla (ej. Confirmación de Pedido)",
    )
    evento: EventoPlantilla = Field(
        description="Contexto de uso: CONFIRMACION, LISTO, SENA u OTRO"
    )
    contenido: str = Field(
        min_length=1,
        description="Texto con placeholders opcionales {cliente}, {detalle} y {total}",
    )

    @field_validator("nombre", "contenido")
    @classmethod
    def validar_texto_no_vacio(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El campo no puede estar vacío")
        return limpio


class PlantillaWhatsappUpdate(BaseModel):
    """DTO para actualizaciones parciales (PATCH) de una plantilla activa."""

    nombre: str | None = Field(default=None, min_length=1, max_length=100)
    evento: EventoPlantilla | None = None
    contenido: str | None = Field(default=None, min_length=1)

    @field_validator("nombre", "contenido")
    @classmethod
    def validar_texto_no_vacio(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El campo no puede estar vacío")
        return limpio

    @model_validator(mode="after")
    def validar_campos_no_nulos(self) -> "PlantillaWhatsappUpdate":
        for campo in ("nombre", "evento", "contenido"):
            if campo in self.model_fields_set and getattr(self, campo) is None:
                raise ValueError(f"El campo '{campo}' no puede ser nulo")
        return self


class PlantillaWhatsappResponse(BaseModel):
    """Esquema de respuesta serializable desde el modelo ORM PlantillaWhatsapp."""

    id: int = Field(gt=0)
    nombre: str
    evento: str
    contenido: str
    creado_en: datetime
    actualizado_en: datetime
    eliminado_en: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class PlantillaRenderRequest(BaseModel):
    """Parámetros para interpolar {cliente}, {detalle} y {total} desde un pedido o valores directos."""

    venta_id: int | None = Field(
        default=None,
        gt=0,
        description="ID opcional de un pedido/venta para autocompletar cliente, detalle, total y WhatsApp",
    )
    cliente: str | None = Field(default=None, max_length=150)
    detalle: str | None = None
    total: Decimal | None = Field(default=None, ge=0)
    whatsapp: str | None = Field(default=None, max_length=30)


class PlantillaRenderResponse(BaseModel):
    """Texto final interpolado listo para copiar y enlace directo wa.me."""

    plantilla_id: int = Field(gt=0)
    plantilla_nombre: str
    evento: str
    mensaje_renderizado: str
    whatsapp_url: str
