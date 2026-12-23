from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic_core import PydanticCustomError

from app.schemas.venta import MEDIOS_PAGO_PERMITIDOS


class ActualizacionPrecioCompraCreate(BaseModel):
    """Vínculo opcional de una compra para actualizar el costo de reposición de un insumo."""

    insumo_id: int = Field(gt=0, description="ID del insumo activo a actualizar")
    precio_unitario: Decimal = Field(
        description="Nuevo costo de reposición unitario en Decimal (>= 0)"
    )

    @field_validator("precio_unitario")
    @classmethod
    def validar_precio_no_negativo(cls, valor: Decimal) -> Decimal:
        if not valor.is_finite() or valor < Decimal("0"):
            raise PydanticCustomError(
                "MD-INSU-003",
                "El costo de reposición no puede ser negativo.",
            )
        return valor


class CompraCreate(BaseModel):
    """DTO de entrada para registrar un egreso de compra de insumos (Append-Only)."""

    fecha: date | None = Field(
        default=None,
        description="Fecha del gasto (YYYY-MM-DD); por defecto la fecha actual",
    )
    proveedor_id: int | None = Field(
        default=None, gt=0, description="ID del proveedor activo asociado (opcional)"
    )
    descripcion: str = Field(
        min_length=1, description="Detalle de los insumos comprados"
    )
    monto_total: Decimal = Field(description="Importe total abonado (> 0 en Decimal)")
    medio_pago: str = Field(
        description="Medio de pago (EFECTIVO, MERCADO_PAGO, CUENTA_DNI o TRANSFERENCIA)"
    )
    actualizaciones_precios: list[ActualizacionPrecioCompraCreate] = Field(
        default_factory=list,
        description="Lista opcional de insumos cuyo costo_reposicion se actualizará vinculado a la compra",
    )

    @field_validator("descripcion")
    @classmethod
    def validar_descripcion_no_vacia(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("La descripción no puede estar vacía")
        return limpio

    @field_validator("monto_total")
    @classmethod
    def validar_monto_positivo(cls, valor: Decimal) -> Decimal:
        if not valor.is_finite() or valor <= Decimal("0"):
            raise PydanticCustomError(
                "MD-CLIC-002",
                "El monto de la compra debe ser mayor a cero.",
            )
        return valor

    @field_validator("medio_pago")
    @classmethod
    def validar_medio_pago(cls, valor: str) -> str:
        if valor not in MEDIOS_PAGO_PERMITIDOS:
            raise PydanticCustomError(
                "MD-CLIC-003",
                "Medio de pago no reconocido por el sistema.",
            )
        return valor


class CompraResponse(BaseModel):
    """Esquema de respuesta de una compra registrada con datos opcionales de proveedor."""

    id: int = Field(gt=0)
    fecha: date
    proveedor_id: int | None = None
    proveedor_nombre: str | None = None
    descripcion: str
    monto_total: Decimal
    medio_pago: str
    creado_en: datetime
    precios_actualizados: int = 0

    model_config = ConfigDict(from_attributes=True)
