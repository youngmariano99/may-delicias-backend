from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import case, func, literal, select
from sqlalchemy.orm import Session

from app.models.compra import Compra
from app.models.nota_credito import NotaCredito
from app.models.producto import Producto
from app.models.venta import Venta, VentaItem

_CERO = Decimal("0.00")


class ReportesRepository:
    """Consultas SQLAlchemy 2.0 separadas por CTE/subconsulta sin duplicación por cardinalidad."""

    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _limites_utc(desde: date, hasta: date) -> tuple[datetime, datetime]:
        inicio = datetime.combine(desde, time.min, tzinfo=UTC)
        fin_exclusivo = datetime.combine(hasta + timedelta(days=1), time.min, tzinfo=UTC)
        return inicio, fin_exclusivo

    def obtener_agregados_ventas_y_notas(
        self, desde: date, hasta: date
    ) -> dict[str, Any]:
        """Agrega ventas y notas_credito mediante CTE previa (1 fila por venta, cero fan-out)."""
        inicio, fin_exclusivo = self._limites_utc(desde, hasta)

        notas_por_venta = (
            select(
                NotaCredito.venta_id.label("venta_id"),
                func.coalesce(func.sum(NotaCredito.monto), _CERO).label("total_nc"),
            )
            .group_by(NotaCredito.venta_id)
            .cte("notas_por_venta")
        )

        nc_venta = func.coalesce(notas_por_venta.c.total_nc, _CERO)
        neto_venta = func.greatest(Venta.total - nc_venta, _CERO)

        cobrado_expr = case(
            (Venta.estado_pago == "PAGADO", neto_venta),
            (Venta.estado_pago == "SENA", func.least(Venta.monto_sena, neto_venta)),
            else_=literal(_CERO),
        )
        pendiente_expr = case(
            (Venta.estado_pedido == "CANCELADO", literal(_CERO)),
            (Venta.estado_pago == "PAGADO", literal(_CERO)),
            (
                Venta.estado_pago == "SENA",
                func.greatest(neto_venta - Venta.monto_sena, _CERO),
            ),
            else_=neto_venta,
        )

        stmt = (
            select(
                func.count(Venta.id).label("cantidad_ventas"),
                func.coalesce(func.sum(Venta.total), _CERO).label("ventas_brutas"),
                func.coalesce(func.sum(nc_venta), _CERO).label("total_notas_credito"),
                func.coalesce(func.sum(cobrado_expr), _CERO).label(
                    "ventas_cobradas_netas"
                ),
                func.coalesce(func.sum(pendiente_expr), _CERO).label(
                    "saldo_pendiente_cobro"
                ),
            )
            .select_from(Venta)
            .outerjoin(notas_por_venta, notas_por_venta.c.venta_id == Venta.id)
            .where(
                Venta.creado_en >= inicio,
                Venta.creado_en < fin_exclusivo,
            )
        )
        row = self.db.execute(stmt).mappings().one()
        return {
            "cantidad_ventas": int(row["cantidad_ventas"]),
            "ventas_brutas": Decimal(row["ventas_brutas"]),
            "total_notas_credito": Decimal(row["total_notas_credito"]),
            "ventas_cobradas_netas": Decimal(row["ventas_cobradas_netas"]),
            "saldo_pendiente_cobro": Decimal(row["saldo_pendiente_cobro"]),
        }

    def obtener_costo_historico_vendido(self, desde: date, hasta: date) -> Decimal:
        """Calcula SUM(cantidad * venta_items.costo_unitario) congelado en consulta separada."""
        inicio, fin_exclusivo = self._limites_utc(desde, hasta)
        stmt = (
            select(
                func.coalesce(
                    func.sum(VentaItem.cantidad * VentaItem.costo_unitario), _CERO
                )
            )
            .select_from(VentaItem)
            .join(Venta, Venta.id == VentaItem.venta_id)
            .where(
                Venta.creado_en >= inicio,
                Venta.creado_en < fin_exclusivo,
                Venta.estado_pedido != "CANCELADO",
            )
        )
        total = self.db.scalar(stmt)
        return Decimal(total) if total is not None else _CERO

    def obtener_agregados_compras(self, desde: date, hasta: date) -> dict[str, Any]:
        """Suma egresos de compras en consulta separada usando idx_compras_fecha_proveedor."""
        stmt = select(
            func.count(Compra.id).label("cantidad_compras"),
            func.coalesce(func.sum(Compra.monto_total), _CERO).label("total_compras"),
        ).where(
            Compra.fecha >= desde,
            Compra.fecha <= hasta,
        )
        row = self.db.execute(stmt).mappings().one()
        return {
            "cantidad_compras": int(row["cantidad_compras"]),
            "total_compras": Decimal(row["total_compras"]),
        }

    def obtener_ranking_productos(
        self,
        *,
        desde: date,
        hasta: date,
        ordenar_por: str = "margen",
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """Agrega volumen, ingresos y margen histórico por producto sin mezclar tablas 1:N."""
        inicio, fin_exclusivo = self._limites_utc(desde, hasta)
        unidades_expr = func.coalesce(func.sum(VentaItem.cantidad), Decimal("0.0000"))
        ingresos_expr = func.coalesce(
            func.sum(VentaItem.cantidad * VentaItem.precio_unitario), _CERO
        )
        costo_expr = func.coalesce(
            func.sum(VentaItem.cantidad * VentaItem.costo_unitario), _CERO
        )
        margen_expr = ingresos_expr - costo_expr

        orden = (
            (unidades_expr.desc(), margen_expr.desc(), Producto.id.asc())
            if ordenar_por == "volumen"
            else (margen_expr.desc(), unidades_expr.desc(), Producto.id.asc())
        )

        stmt = (
            select(
                Producto.id.label("producto_id"),
                Producto.sku,
                Producto.nombre,
                unidades_expr.label("unidades_vendidas"),
                ingresos_expr.label("ingresos_brutos"),
                costo_expr.label("costo_historico"),
                margen_expr.label("margen_total"),
            )
            .select_from(VentaItem)
            .join(Venta, Venta.id == VentaItem.venta_id)
            .join(Producto, Producto.id == VentaItem.producto_id)
            .where(
                Venta.creado_en >= inicio,
                Venta.creado_en < fin_exclusivo,
                Venta.estado_pedido != "CANCELADO",
            )
            .group_by(Producto.id, Producto.sku, Producto.nombre)
            .order_by(*orden)
            .limit(limit)
        )
        return [dict(row) for row in self.db.execute(stmt).mappings().all()]
