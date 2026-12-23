from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class NotaCreditoCreate(BaseModel):
    """DTO de entrada para emitir una nota de crédito inmutable (Append-Only)."""

    venta_id: int = Field(gt=0, description="ID de la venta a anular total o parcialmente")
    monto: Decimal = Field(gt=0, description="Importe a compensar en Decimal (> 0)")
    motivo: str = Field(
        min_length=1,
        description="Justificación comercial u operativa de la anulación",
    )

    @field_validator("monto")
    @classmethod
    def validar_monto_finito(cls, valor: Decimal) -> Decimal:
        if not valor.is_finite() or valor <= Decimal("0"):
            raise ValueError("El monto debe ser un número Decimal mayor a cero")
        return valor

    @field_validator("motivo")
    @classmethod
    def validar_motivo_no_vacio(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El motivo no puede estar vacío")
        return limpio


class NotaCreditoResponse(BaseModel):
    """Esquema de respuesta serializable desde el modelo ORM NotaCredito."""

    id: int = Field(gt=0)
    venta_id: int = Field(gt=0)
    monto: Decimal
    motivo: str
    creado_en: datetime

    model_config = ConfigDict(from_attributes=True)
