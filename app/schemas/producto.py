from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class ProductoCreate(BaseModel):
    """Esquema para la creación de productos e insumos con validación estricta."""

    sku: str = Field(
        min_length=1,
        max_length=50,
        description="Código SKU único del producto o insumo",
    )
    nombre: str = Field(
        min_length=1,
        max_length=150,
        description="Nombre identificatorio del producto",
    )
    descripcion: str | None = Field(
        default=None,
        description="Descripción o detalles adicionales del producto",
    )
    tipo: Literal["insumo", "elaborado"] = Field(
        description="Tipo de producto obligatorio: 'insumo' o 'elaborado' (sin valor por defecto)",
    )
    categoria_id: int = Field(
        gt=0,
        description="ID de la categoría asociada (debe ser mayor a 0)",
    )
    precio_venta: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        description="Precio de venta al público (>= 0)",
    )
    costo_unitario: Decimal | None = Field(
        default=None,
        ge=0,
        description="Costo unitario o de reposición (>= 0 si está definido)",
    )
    stock_actual: Decimal = Field(
        default=Decimal("0.0000"),
        ge=0,
        description="Cantidad actual disponible en inventario (>= 0)",
    )
    stock_minimo: Decimal = Field(
        default=Decimal("0.0000"),
        ge=0,
        description="Punto de reposición o stock mínimo (>= 0)",
    )
    unidad_medida: str = Field(
        default="unidad",
        min_length=1,
        max_length=20,
        description="Unidad de medida (ej. 'kg', 'unidad', 'litro', 'docena')",
    )


class ProductoResponse(ProductoCreate):
    """Esquema de respuesta serializable desde modelos ORM de SQLAlchemy."""

    id: int = Field(gt=0, description="Identificador único del producto")
    creado_en: datetime = Field(description="Fecha y hora de creación con zona horaria")
    eliminado_en: datetime | None = Field(
        default=None,
        description="Fecha de baja lógica si el producto fue soft-deleted",
    )

    model_config = ConfigDict(from_attributes=True)
