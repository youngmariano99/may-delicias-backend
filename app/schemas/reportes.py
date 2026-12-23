from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class ResumenFinancieroResponse(BaseModel):
    """Métricas financieras consolidadas por rango de fechas en Decimal estricto."""

    desde: date
    hasta: date
    cantidad_ventas: int = Field(ge=0)
    ventas_brutas: Decimal
    total_notas_credito: Decimal
    ventas_cobradas_netas: Decimal
    saldo_pendiente_cobro: Decimal
    costo_historico_vendido: Decimal
    total_compras: Decimal
    cantidad_compras: int = Field(ge=0)
    ganancia_bruta_historica: Decimal
    ganancia_neta_estimada: Decimal


class ProductoRankingItemResponse(BaseModel):
    """Métricas históricas agregadas de un producto en el período consultado."""

    producto_id: int = Field(gt=0)
    sku: str
    nombre: str
    unidades_vendidas: Decimal
    ingresos_brutos: Decimal
    costo_historico: Decimal
    margen_total: Decimal
    margen_pct: Decimal | None = None


class RankingProductosResponse(BaseModel):
    """Top de productos ordenados por margen o volumen en un rango de fechas."""

    desde: date
    hasta: date
    ordenar_por: Literal["margen", "volumen"]
    productos: list[ProductoRankingItemResponse]
