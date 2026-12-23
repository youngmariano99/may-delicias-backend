from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic_core import PydanticCustomError


class InsumoCreate(BaseModel):
    """Esquema de entrada para registrar un insumo con costo de reposición en Decimal."""

    external_id: str | None = Field(
        default=None,
        max_length=100,
        description="Clave externa única para migraciones/UPSERT (opcional)",
    )
    nombre: str = Field(
        min_length=1,
        max_length=150,
        description="Nombre del insumo o materia prima",
    )
    unidad_medida: str = Field(
        min_length=1,
        max_length=20,
        description="Unidad base (kg, g, l, ml, unidad)",
    )
    proveedor_habitual_id: int | None = Field(
        default=None,
        gt=0,
        description="ID del proveedor habitual activo (opcional)",
    )
    costo_reposicion: Decimal = Field(
        description="Costo vigente por unidad de medida (>= 0 en Decimal)",
    )

    @field_validator("external_id")
    @classmethod
    def normalizar_external_id(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = valor.strip()
        return limpio or None

    @field_validator("nombre", "unidad_medida")
    @classmethod
    def validar_texto_no_vacio(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El campo no puede estar vacío")
        return limpio

    @field_validator("costo_reposicion")
    @classmethod
    def validar_costo_no_negativo(cls, valor: Decimal) -> Decimal:
        if valor < Decimal("0"):
            raise PydanticCustomError(
                "MD-INSU-003",
                "El costo de reposición no puede ser negativo.",
            )
        return valor


class InsumoUpdate(BaseModel):
    """Esquema para actualizaciones parciales (PATCH) de un insumo."""

    external_id: str | None = Field(
        default=None,
        max_length=100,
        description="Clave externa única (opcional)",
    )
    nombre: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
        description="Nombre del insumo",
    )
    unidad_medida: str | None = Field(
        default=None,
        min_length=1,
        max_length=20,
        description="Unidad de medida",
    )
    proveedor_habitual_id: int | None = Field(
        default=None,
        gt=0,
        description="ID del proveedor habitual activo",
    )
    costo_reposicion: Decimal | None = Field(
        default=None,
        description="Nuevo costo de reposición (>= 0 en Decimal)",
    )

    @field_validator("external_id")
    @classmethod
    def normalizar_external_id(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = valor.strip()
        return limpio or None

    @field_validator("nombre", "unidad_medida")
    @classmethod
    def validar_texto_no_vacio(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El campo no puede estar vacío")
        return limpio

    @field_validator("costo_reposicion")
    @classmethod
    def validar_costo_no_negativo(cls, valor: Decimal | None) -> Decimal | None:
        if valor is not None and valor < Decimal("0"):
            raise PydanticCustomError(
                "MD-INSU-003",
                "El costo de reposición no puede ser negativo.",
            )
        return valor

    @model_validator(mode="after")
    def validar_campos_no_nulos(self) -> "InsumoUpdate":
        """Evita asignar null explícitamente a columnas NOT NULL en PostgreSQL."""
        for campo in ("nombre", "unidad_medida", "costo_reposicion"):
            if campo in self.model_fields_set and getattr(self, campo) is None:
                raise ValueError(f"El campo '{campo}' no puede ser nulo")
        return self


class InsumoResponse(BaseModel):
    """Esquema de respuesta serializable desde el modelo ORM Insumo."""

    id: int = Field(gt=0)
    external_id: str | None = None
    nombre: str
    unidad_medida: str
    proveedor_habitual_id: int | None = None
    costo_reposicion: Decimal
    creado_en: datetime
    actualizado_en: datetime
    eliminado_en: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class HistorialPrecioInsumoResponse(BaseModel):
    """Esquema de respuesta cronológico de precios con datos opcionales de proveedor y compra."""

    id: int = Field(gt=0)
    insumo_id: int = Field(gt=0)
    insumo_nombre: str | None = None
    insumo_unidad_medida: str | None = None
    proveedor_id: int | None = None
    proveedor_nombre: str | None = None
    compra_id: int | None = None
    compra_fecha: date | None = None
    compra_descripcion: str | None = None
    precio_unitario: Decimal
    registrado_en: datetime

    model_config = ConfigDict(from_attributes=True)


class ProductoAfectadoImpactoResponse(BaseModel):
    """Impacto proyectado de un cambio de precio de insumo sobre un producto."""

    producto_id: int = Field(gt=0)
    sku: str
    nombre: str
    precio_venta: Decimal
    costo_actual: Decimal | None = None
    costo_proyectado: Decimal | None = None
    diferencia_costo: Decimal | None = None
    margen_actual_pct: Decimal | None = None
    margen_proyectado_pct: Decimal | None = None


class ImpactoPrecioInsumoResponse(BaseModel):
    """Previsualización sin persistencia del impacto de nuevo_costo en productos afectados."""

    insumo_id: int = Field(gt=0)
    insumo_nombre: str
    costo_actual: Decimal
    nuevo_costo: Decimal
    productos_afectados: list[ProductoAfectadoImpactoResponse]
