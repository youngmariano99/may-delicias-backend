from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class CategoriaCreate(BaseModel):
    """Esquema de entrada para crear una categoría de productos."""

    nombre: str = Field(
        min_length=1,
        max_length=100,
        description="Nombre único de la categoría",
    )

    @field_validator("nombre")
    @classmethod
    def validar_nombre_no_vacio(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El nombre de la categoría no puede estar vacío")
        return limpio


class CategoriaUpdate(BaseModel):
    """Esquema para actualizaciones parciales (PATCH) de una categoría."""

    nombre: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="Nuevo nombre único de la categoría",
    )

    @field_validator("nombre")
    @classmethod
    def validar_nombre_no_vacio(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El nombre de la categoría no puede estar vacío")
        return limpio

    @model_validator(mode="after")
    def validar_campos_no_nulos(self) -> "CategoriaUpdate":
        if "nombre" in self.model_fields_set and self.nombre is None:
            raise ValueError("El campo 'nombre' no puede ser nulo")
        return self


class CategoriaResponse(BaseModel):
    """Esquema de respuesta serializable desde el modelo ORM Categoria."""

    id: int = Field(gt=0)
    nombre: str
    creado_en: datetime
    actualizado_en: datetime
    eliminado_en: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
