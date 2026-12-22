from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ProductoCreate(BaseModel):
    """Esquema para alta rápida de productos con control de stock opcional y Decimal estricto."""

    sku: str = Field(
        min_length=1,
        max_length=50,
        description="Código SKU único del producto",
    )
    nombre: str = Field(
        min_length=1,
        max_length=150,
        description="Nombre comercial del producto",
    )
    categoria_id: int = Field(
        gt=0,
        description="ID de la categoría activa asociada",
    )
    precio_venta: Decimal = Field(
        ge=0,
        description="Precio de venta vigente (>= 0)",
    )
    costo_unitario_manual: Decimal | None = Field(
        default=None,
        ge=0,
        description="Costo unitario manual opcional cuando no hay receta con cantidades (>= 0)",
    )
    rinde_unidades: Decimal | None = Field(
        default=None,
        gt=0,
        description="Rendimiento por tanda para Batch Costing (> 0 si se informa)",
    )
    controla_stock: bool = Field(
        default=False,
        description="Habilita o desactiva el control/descuento estricto de stock",
    )
    stock_actual: Decimal = Field(
        default=Decimal("0.0000"),
        ge=0,
        description="Existencia física actual (>= 0)",
    )

    @field_validator("sku", "nombre")
    @classmethod
    def validar_texto_no_vacio(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El campo no puede estar vacío")
        return limpio


class ProductoUpdate(BaseModel):
    """Esquema para actualizaciones parciales (PATCH) de productos."""

    sku: str | None = Field(
        default=None,
        min_length=1,
        max_length=50,
        description="Código SKU único del producto",
    )
    nombre: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
        description="Nombre comercial del producto",
    )
    categoria_id: int | None = Field(
        default=None,
        gt=0,
        description="ID de la categoría activa asociada",
    )
    precio_venta: Decimal | None = Field(
        default=None,
        ge=0,
        description="Precio de venta vigente (>= 0)",
    )
    costo_unitario_manual: Decimal | None = Field(
        default=None,
        ge=0,
        description="Costo unitario manual opcional (>= 0)",
    )
    rinde_unidades: Decimal | None = Field(
        default=None,
        gt=0,
        description="Rendimiento por tanda (> 0)",
    )
    controla_stock: bool | None = Field(
        default=None,
        description="Habilita o desactiva el control estricto de stock",
    )
    stock_actual: Decimal | None = Field(
        default=None,
        ge=0,
        description="Existencia física actual (>= 0)",
    )

    @field_validator("sku", "nombre")
    @classmethod
    def validar_texto_no_vacio(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El campo no puede estar vacío")
        return limpio

    @model_validator(mode="after")
    def validar_campos_no_nulos(self) -> "ProductoUpdate":
        """Evita asignar null explícitamente a columnas NOT NULL en PostgreSQL."""
        campos_no_nulos = (
            "sku",
            "nombre",
            "categoria_id",
            "precio_venta",
            "controla_stock",
            "stock_actual",
        )
        for campo in campos_no_nulos:
            if campo in self.model_fields_set and getattr(self, campo) is None:
                raise ValueError(f"El campo '{campo}' no puede ser nulo")
        return self


class ProductoResponse(BaseModel):
    """Esquema de respuesta serializable desde el modelo ORM Producto."""

    id: int = Field(gt=0)
    sku: str
    nombre: str
    categoria_id: int = Field(gt=0)
    precio_venta: Decimal
    costo_unitario_manual: Decimal | None = None
    rinde_unidades: Decimal | None = None
    controla_stock: bool
    stock_actual: Decimal
    costo_vigente: Decimal | None = None
    margen_pct: Decimal | None = None
    creado_en: datetime
    actualizado_en: datetime
    eliminado_en: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
