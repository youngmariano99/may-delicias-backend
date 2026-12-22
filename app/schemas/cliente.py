from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ClienteCreate(BaseModel):
    """Esquema de entrada para registrar un nuevo cliente frecuente."""

    nombre: str = Field(
        min_length=1,
        max_length=150,
        description="Nombre y apellido del cliente",
    )
    whatsapp: str | None = Field(
        default=None,
        max_length=30,
        description="Teléfono o número de WhatsApp de contacto",
    )
    notas: str | None = Field(
        default=None,
        description="Dirección habitual o preferencias de entrega",
    )

    @field_validator("nombre")
    @classmethod
    def validar_nombre_no_vacio(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El nombre del cliente no puede estar vacío")
        return limpio

    @field_validator("whatsapp", "notas")
    @classmethod
    def normalizar_opcional(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = valor.strip()
        return limpio or None


class ClienteUpdate(BaseModel):
    """Esquema para actualizaciones parciales (PATCH) de un cliente."""

    nombre: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
        description="Nombre y apellido del cliente",
    )
    whatsapp: str | None = Field(
        default=None,
        max_length=30,
        description="Teléfono o WhatsApp de contacto",
    )
    notas: str | None = Field(
        default=None,
        description="Dirección habitual o preferencias",
    )

    @field_validator("nombre")
    @classmethod
    def validar_nombre_no_vacio(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El nombre del cliente no puede estar vacío")
        return limpio

    @field_validator("whatsapp", "notas")
    @classmethod
    def normalizar_opcional(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = valor.strip()
        return limpio or None

    @model_validator(mode="after")
    def validar_campos_no_nulos(self) -> "ClienteUpdate":
        if "nombre" in self.model_fields_set and self.nombre is None:
            raise ValueError("El campo 'nombre' no puede ser nulo")
        return self


class ClienteResponse(BaseModel):
    """Esquema de respuesta serializable desde el modelo ORM Cliente."""

    id: int = Field(gt=0)
    nombre: str
    whatsapp: str | None = None
    notas: str | None = None
    creado_en: datetime
    actualizado_en: datetime
    eliminado_en: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
