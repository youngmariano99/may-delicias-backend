from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic_core import PydanticCustomError


class MovimientoStockCreate(BaseModel):
    """DTO para registrar una ENTRADA o AJUSTE manual en el kardex de stock."""

    producto_id: int = Field(gt=0, description="ID del producto activo")
    tipo: Literal["ENTRADA", "AJUSTE"] = Field(
        description="Tipo de movimiento manual permitido (ENTRADA o AJUSTE)"
    )
    cantidad: Decimal = Field(
        description="Cantidad en Decimal (> 0 para ENTRADA; <> 0 para AJUSTE)"
    )
    observaciones: str | None = Field(
        default=None,
        description="Detalle u observación del ingreso o ajuste de inventario",
    )

    @field_validator("cantidad")
    @classmethod
    def validar_cantidad_no_cero(cls, valor: Decimal) -> Decimal:
        if not valor.is_finite():
            raise ValueError("La cantidad debe ser un número Decimal finito")
        if valor == Decimal("0"):
            raise PydanticCustomError(
                "MD-STCK-001",
                "La cantidad del movimiento de stock no puede ser cero.",
            )
        return valor

    @field_validator("observaciones")
    @classmethod
    def normalizar_observaciones(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = valor.strip()
        return limpio or None

    @model_validator(mode="after")
    def validar_signo_segun_tipo(self) -> "MovimientoStockCreate":
        if self.tipo == "ENTRADA" and self.cantidad < Decimal("0"):
            raise ValueError("Una ENTRADA de stock debe tener cantidad positiva")
        return self


class MovimientoStockResponse(BaseModel):
    """Respuesta inmutable de un movimiento del kardex de stock."""

    id: int = Field(gt=0)
    producto_id: int = Field(gt=0)
    tipo: str
    cantidad: Decimal
    venta_id: int | None = None
    observaciones: str | None = None
    creado_en: datetime
    stock_actual_resultante: Decimal | None = None

    model_config = ConfigDict(from_attributes=True)
