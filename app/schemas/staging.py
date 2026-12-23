from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StagingFilaCreate(BaseModel):
    """Fila cruda de lista de precios de proveedor (se persiste intacta en VARCHAR)."""

    external_id_raw: str | None = Field(
        default=None, max_length=100, description="Código externo del proveedor sin limpiar"
    )
    nombre_raw: str | None = Field(
        default=None, max_length=255, description="Nombre del insumo sin limpiar"
    )
    precio_raw: str | None = Field(
        default=None, max_length=50, description="Precio en texto plano para validación previa"
    )
    proveedor_raw: str | None = Field(
        default=None, max_length=150, description="Nombre del proveedor en el archivo"
    )


class StagingLoteCreate(BaseModel):
    """Lote de filas crudas a ingestar en staging_precios_proveedor."""

    filas: list[StagingFilaCreate] = Field(
        ..., min_length=1, description="Listado de filas crudas a cargar en staging"
    )


class StagingFilaValidada(BaseModel):
    """Resultado de normalización (TRIM) y validación Decimal de una fila de staging."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    external_id_raw: str | None
    external_id_limpio: str | None
    nombre_raw: str | None
    nombre_limpio: str | None
    precio_raw: str | None
    precio_decimal: Decimal | None
    proveedor_raw: str | None
    proveedor_limpio: str | None
    es_valida: bool
    errores: list[str]
    cargado_en: datetime


class StagingResumenResponse(BaseModel):
    """Resumen de auditoría de un lote en staging separado en filas válidas y observadas."""

    total_filas: int
    total_validas: int
    total_observadas: int
    filas_validas: list[StagingFilaValidada]
    filas_observadas: list[StagingFilaValidada]


class StagingProcesarItemResponse(BaseModel):
    """Resultado individual de un insumo procesado vía UPSERT desde staging."""

    insumo_id: int
    external_id: str
    nombre: str
    proveedor_id: int | None
    costo_anterior: Decimal | None
    costo_nuevo: Decimal
    accion: Literal["CREADO", "ACTUALIZADO", "SIN_CAMBIOS"]


class StagingProcesarResponse(BaseModel):
    """Resumen transaccional del procesamiento UPSERT desde staging_precios_proveedor."""

    total_procesadas: int
    creados: int
    actualizados: int
    sin_cambios: int
    historial_registrado: int
    filas_staging_limpiadas: int
    detalle: list[StagingProcesarItemResponse]
