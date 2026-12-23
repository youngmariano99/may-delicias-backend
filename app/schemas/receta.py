from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic_core import PydanticCustomError

_MSG_MERMA_INVALIDA = "La merma debe ser un porcentaje entre 0% y menor a 100%."


def _validar_merma_rango(valor: Decimal) -> Decimal:
    """Valida que merma_pct sea finito y cumpla 0 <= merma_pct < 100 (MD-PROD-006)."""
    if not valor.is_finite() or valor < Decimal("0") or valor >= Decimal("100"):
        raise PydanticCustomError("MD-PROD-006", _MSG_MERMA_INVALIDA)
    return valor


def _validar_cantidad_tanda(valor: Decimal | None) -> Decimal | None:
    """Permite None (Nivel 1) o exige cantidad_tanda > 0 (Nivel 2)."""
    if valor is None:
        return None
    if not valor.is_finite() or valor <= Decimal("0"):
        raise ValueError("cantidad_tanda debe ser mayor a cero cuando se informa")
    return valor


class RecetaInsumoCreate(BaseModel):
    """DTO para vincular un insumo a la receta de un producto (Nivel 1 o Nivel 2)."""

    insumo_id: int = Field(gt=0, description="ID del insumo activo a vincular")
    cantidad_tanda: Decimal | None = Field(
        default=None,
        description="Cantidad requerida por tanda (> 0 en Nivel 2; None en Nivel 1)",
    )
    merma_pct: Decimal = Field(
        default=Decimal("0.00"),
        description="Porcentaje de merma estimada (0 <= merma_pct < 100)",
    )

    @field_validator("cantidad_tanda")
    @classmethod
    def validar_cantidad(cls, valor: Decimal | None) -> Decimal | None:
        return _validar_cantidad_tanda(valor)

    @field_validator("merma_pct")
    @classmethod
    def validar_merma(cls, valor: Decimal) -> Decimal:
        return _validar_merma_rango(valor)


class RecetaInsumoUpdate(BaseModel):
    """DTO para actualizar un insumo de la receta (ej. transición de Nivel 1 a Nivel 2)."""

    cantidad_tanda: Decimal | None = Field(
        default=None,
        description="Cantidad por tanda (> 0 para Nivel 2 o None para Nivel 1)",
    )
    merma_pct: Decimal | None = Field(
        default=None,
        description="Porcentaje de merma (0 <= merma_pct < 100)",
    )

    @field_validator("cantidad_tanda")
    @classmethod
    def validar_cantidad(cls, valor: Decimal | None) -> Decimal | None:
        return _validar_cantidad_tanda(valor)

    @field_validator("merma_pct")
    @classmethod
    def validar_merma(cls, valor: Decimal | None) -> Decimal | None:
        if valor is None:
            return None
        return _validar_merma_rango(valor)

    @model_validator(mode="after")
    def validar_merma_no_nula(self) -> "RecetaInsumoUpdate":
        """Impide asignar null explícitamente a merma_pct (columna NOT NULL)."""
        if "merma_pct" in self.model_fields_set and self.merma_pct is None:
            raise PydanticCustomError("MD-PROD-006", _MSG_MERMA_INVALIDA)
        return self


class RecetaInsumoResponse(BaseModel):
    """Respuesta enriquecida de un renglón de receta progresiva."""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(gt=0)
    producto_id: int = Field(gt=0)
    insumo_id: int = Field(gt=0)
    insumo_nombre: str | None = None
    insumo_unidad_medida: str | None = None
    insumo_costo_reposicion: Decimal | None = None
    cantidad_tanda: Decimal | None = None
    merma_pct: Decimal
    nivel: Literal[1, 2]
    creado_en: datetime
    actualizado_en: datetime
