from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.repositories.reportes_repository import ReportesRepository
from app.schemas.reportes import (
    ProductoRankingItemResponse,
    RankingProductosResponse,
    ResumenFinancieroResponse,
)

_CERO = Decimal("0.00")
_CIEN = Decimal("100")
_DOS_DECIMALES = Decimal("0.01")
_CUATRO_DECIMALES = Decimal("0.0001")


class ReportesService:
    """Lógica de negocio del Tablero de Control financiero en Decimal estricto (sin float)."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ReportesRepository(db)

    @staticmethod
    def _resolver_rango(
        desde: date | None, hasta: date | None
    ) -> tuple[date, date]:
        """Normaliza rango de fechas (por defecto últimos 30 días) y valida desde <= hasta."""
        hoy = datetime.now(UTC).date()
        fecha_hasta = hasta if hasta is not None else hoy
        fecha_desde = (
            desde if desde is not None else fecha_hasta - timedelta(days=30)
        )
        if fecha_desde > fecha_hasta:
            raise AppError(
                codigo="MD-CORE-001",
                mensaje="Algunos datos ingresados no son válidos. Revisá los campos marcados.",
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            )
        return fecha_desde, fecha_hasta

    @staticmethod
    def _q2(valor: Decimal) -> Decimal:
        return valor.quantize(_DOS_DECIMALES, rounding=ROUND_HALF_UP)

    def obtener_resumen(
        self,
        *,
        desde: date | None = None,
        hasta: date | None = None,
    ) -> ResumenFinancieroResponse:
        """Consolida ventas netas, saldos pendientes, costo histórico congelado, compras y ganancia."""
        fecha_desde, fecha_hasta = self._resolver_rango(desde, hasta)

        ventas = self.repo.obtener_agregados_ventas_y_notas(fecha_desde, fecha_hasta)
        costo_historico = self._q2(
            self.repo.obtener_costo_historico_vendido(fecha_desde, fecha_hasta)
        )
        compras = self.repo.obtener_agregados_compras(fecha_desde, fecha_hasta)

        ventas_brutas = self._q2(ventas["ventas_brutas"])
        total_nc = self._q2(ventas["total_notas_credito"])
        ventas_cobradas_netas = self._q2(ventas["ventas_cobradas_netas"])
        saldo_pendiente = self._q2(ventas["saldo_pendiente_cobro"])
        total_compras = self._q2(compras["total_compras"])

        ganancia_bruta_historica = self._q2(ventas_cobradas_netas - costo_historico)
        ganancia_neta_estimada = self._q2(ventas_cobradas_netas - total_compras)

        return ResumenFinancieroResponse(
            desde=fecha_desde,
            hasta=fecha_hasta,
            cantidad_ventas=ventas["cantidad_ventas"],
            ventas_brutas=ventas_brutas,
            total_notas_credito=total_nc,
            ventas_cobradas_netas=ventas_cobradas_netas,
            saldo_pendiente_cobro=saldo_pendiente,
            costo_historico_vendido=costo_historico,
            total_compras=total_compras,
            cantidad_compras=compras["cantidad_compras"],
            ganancia_bruta_historica=ganancia_bruta_historica,
            ganancia_neta_estimada=ganancia_neta_estimada,
        )

    def obtener_ranking(
        self,
        *,
        desde: date | None = None,
        hasta: date | None = None,
        ordenar_por: Literal["margen", "volumen"] = "margen",
        limit: int = 10,
    ) -> RankingProductosResponse:
        """Retorna el ranking de productos por margen o volumen sobre precios/costos congelados."""
        fecha_desde, fecha_hasta = self._resolver_rango(desde, hasta)
        filas = self.repo.obtener_ranking_productos(
            desde=fecha_desde,
            hasta=fecha_hasta,
            ordenar_por=ordenar_por,
            limit=limit,
        )

        productos: list[ProductoRankingItemResponse] = []
        for fila in filas:
            unidades = Decimal(fila["unidades_vendidas"]).quantize(
                _CUATRO_DECIMALES, rounding=ROUND_HALF_UP
            )
            ingresos = self._q2(Decimal(fila["ingresos_brutos"]))
            costo = self._q2(Decimal(fila["costo_historico"]))
            margen_total = self._q2(ingresos - costo)
            margen_pct = (
                self._q2((margen_total / ingresos) * _CIEN)
                if ingresos > _CERO
                else None
            )
            productos.append(
                ProductoRankingItemResponse(
                    producto_id=int(fila["producto_id"]),
                    sku=str(fila["sku"]),
                    nombre=str(fila["nombre"]),
                    unidades_vendidas=unidades,
                    ingresos_brutos=ingresos,
                    costo_historico=costo,
                    margen_total=margen_total,
                    margen_pct=margen_pct,
                )
            )

        return RankingProductosResponse(
            desde=fecha_desde,
            hasta=fecha_hasta,
            ordenar_por=ordenar_por,
            productos=productos,
        )
