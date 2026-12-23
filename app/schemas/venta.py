from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic_core import PydanticCustomError

MEDIOS_PAGO_PERMITIDOS = frozenset(
    {"EFECTIVO", "MERCADO_PAGO", "CUENTA_DNI", "TRANSFERENCIA"}
)


class VentaItemCreate(BaseModel):
    """Ítem de entrada para un pedido/venta."""

    producto_id: int = Field(gt=0)
    cantidad: Decimal


class VentaCreate(BaseModel):
    """DTO de entrada para registrar un pedido/venta ACID con TICKET_X por defecto."""

    clave_idempotencia: str = Field(min_length=1, max_length=100)
    cliente_id: int | None = Field(default=None, gt=0)
    cliente_ocasional_nombre: str | None = Field(default=None, max_length=150)
    canal_origen: Literal["WHATSAPP", "MESSENGER", "MOSTRADOR"] = "WHATSAPP"
    fecha_entrega: datetime | None = None
    estado_pedido: Literal["PENDIENTE", "ENTREGADO", "CANCELADO"] = "PENDIENTE"
    estado_pago: Literal["PENDIENTE", "SENA", "PAGADO"] = "PENDIENTE"
    medio_pago: str | None = None
    monto_sena: Decimal = Field(default=Decimal("0.00"), ge=0)
    tipo_comprobante: Literal["TICKET_X", "FACTURA_C", "FACTURA_B", "FACTURA_A"] = (
        "TICKET_X"
    )
    observaciones: str | None = None
    items: list[VentaItemCreate]

    @field_validator("clave_idempotencia")
    @classmethod
    def normalizar_clave(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("clave_idempotencia no puede estar vacía")
        return limpio

    @field_validator("cliente_ocasional_nombre", "observaciones")
    @classmethod
    def normalizar_texto_opcional(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = valor.strip()
        return limpio or None

    @field_validator("medio_pago")
    @classmethod
    def validar_medio_pago(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        if valor not in MEDIOS_PAGO_PERMITIDOS:
            raise PydanticCustomError(
                "MD-CLIC-003",
                "Medio de pago no reconocido por el sistema.",
            )
        return valor


class VentaEstadoUpdate(BaseModel):
    """DTO estricto para actualizar únicamente estados operativos/pago de una venta."""

    model_config = ConfigDict(extra="forbid")

    estado_pedido: Literal["PENDIENTE", "ENTREGADO", "CANCELADO"] | None = None
    estado_pago: Literal["PENDIENTE", "SENA", "PAGADO"] | None = None
    medio_pago: str | None = None
    monto_sena: Decimal | None = Field(default=None, ge=0)

    @field_validator("medio_pago")
    @classmethod
    def validar_medio_pago(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        if valor not in MEDIOS_PAGO_PERMITIDOS:
            raise PydanticCustomError(
                "MD-CLIC-003",
                "Medio de pago no reconocido por el sistema.",
            )
        return valor

    @model_validator(mode="after")
    def validar_campos_no_nulos(self) -> "VentaEstadoUpdate":
        """Impide asignar null explícitamente a columnas NOT NULL (estado_pedido, estado_pago, monto_sena)."""
        for campo in ("estado_pedido", "estado_pago", "monto_sena"):
            if campo in self.model_fields_set and getattr(self, campo) is None:
                raise ValueError(f"El campo '{campo}' no puede ser nulo")
        return self


class VentaItemResponse(BaseModel):
    """Esquema de respuesta de cada ítem con precio_unitario y costo_unitario congelados."""

    id: int = Field(gt=0)
    venta_id: int = Field(gt=0)
    producto_id: int = Field(gt=0)
    cantidad: Decimal = Field(gt=0)
    precio_unitario: Decimal = Field(ge=0)
    costo_unitario: Decimal = Field(ge=0)

    model_config = ConfigDict(from_attributes=True)


class VentaResponse(BaseModel):
    """Esquema de respuesta completo de un pedido/venta con desglose TICKET_X/ARCA."""

    id: int = Field(gt=0)
    clave_idempotencia: str
    cliente_id: int | None = None
    cliente_ocasional_nombre: str | None = None
    canal_origen: str
    fecha_entrega: datetime | None = None
    estado_pedido: str
    estado_pago: str
    medio_pago: str | None = None
    monto_sena: Decimal
    tipo_comprobante: str
    base_imponible: Decimal
    iva_21: Decimal
    total: Decimal
    observaciones: str | None = None
    creado_en: datetime
    items: list[VentaItemResponse]

    model_config = ConfigDict(from_attributes=True)
