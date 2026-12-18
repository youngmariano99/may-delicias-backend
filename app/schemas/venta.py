from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class VentaItemCreate(BaseModel):
    producto_id: int = Field(gt=0)
    cantidad: Decimal = Field(gt=0)


class VentaCreate(BaseModel):
    cliente_id: int | None = Field(default=None, gt=0)
    tipo_comprobante: Literal["Factura A", "Factura B", "Factura C", "Ticket"] = "Factura B"
    condicion_iva_receptor: str = Field(default="Consumidor Final", min_length=1, max_length=50)
    metodo_pago: Literal["efectivo", "debito", "credito", "transferencia", "qr"]
    clave_idempotencia: str = Field(min_length=1, max_length=100)
    observaciones: str | None = None
    items: list[VentaItemCreate] = Field(min_length=1)


class VentaItemResponse(BaseModel):
    """Esquema de respuesta para cada ítem de una venta con precio congelado."""

    id: int = Field(gt=0)
    venta_id: int = Field(gt=0)
    producto_id: int = Field(gt=0)
    cantidad: Decimal = Field(gt=0)
    precio_unitario: Decimal = Field(ge=0)
    subtotal: Decimal = Field(ge=0)
    fecha_creacion: datetime

    model_config = ConfigDict(from_attributes=True)


class VentaResponse(BaseModel):
    """Esquema de respuesta completo de una venta con desglose ARCA e ítems."""

    id: int = Field(gt=0)
    cliente_id: int | None = None
    numero_comprobante: str
    tipo_comprobante: str
    condicion_iva_receptor: str
    metodo_pago: str
    base_imponible: Decimal
    iva_21: Decimal
    total: Decimal
    clave_idempotencia: str | None = None
    observaciones: str | None = None
    fecha_creacion: datetime
    items: list[VentaItemResponse]

    model_config = ConfigDict(from_attributes=True)
