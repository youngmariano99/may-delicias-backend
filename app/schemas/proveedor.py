from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ProveedorCreate(BaseModel):
    """Esquema de entrada para registrar un nuevo proveedor."""

    nombre: str = Field(
        min_length=1,
        max_length=150,
        description="Nombre o razón social del proveedor",
    )
    contacto: str | None = Field(
        default=None,
        max_length=100,
        description="Teléfono, WhatsApp o correo electrónico de contacto",
    )
    rubro: str | None = Field(
        default=None,
        max_length=100,
        description="Rubro principal del proveedor (ej. Carnicería, Mayorista)",
    )
    notas: str | None = Field(
        default=None,
        description="Observaciones comerciales o días de entrega",
    )

    @field_validator("nombre")
    @classmethod
    def validar_nombre_no_vacio(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El nombre del proveedor no puede estar vacío")
        return limpio


class ProveedorUpdate(BaseModel):
    """Esquema para actualizaciones parciales (PATCH) de un proveedor."""

    nombre: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
        description="Nombre o razón social del proveedor",
    )
    contacto: str | None = Field(
        default=None,
        max_length=100,
        description="Teléfono, WhatsApp o correo electrónico de contacto",
    )
    rubro: str | None = Field(
        default=None,
        max_length=100,
        description="Rubro principal del proveedor",
    )
    notas: str | None = Field(
        default=None,
        description="Observaciones comerciales",
    )

    @field_validator("nombre")
    @classmethod
    def validar_nombre_no_vacio(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El nombre del proveedor no puede estar vacío")
        return limpio

    @model_validator(mode="after")
    def validar_campos_no_nulos(self) -> "ProveedorUpdate":
        if "nombre" in self.model_fields_set and self.nombre is None:
            raise ValueError("El campo 'nombre' no puede ser nulo")
        return self


class ProveedorResponse(BaseModel):
    """Esquema de respuesta serializable desde el modelo ORM Proveedor."""

    id: int = Field(gt=0)
    nombre: str
    contacto: str | None = None
    rubro: str | None = None
    notas: str | None = None
    creado_en: datetime
    actualizado_en: datetime
    eliminado_en: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
