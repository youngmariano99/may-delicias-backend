from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.producto import Producto
from app.models.venta import MovimientoStock


class StockRepository:
    """Repositorio Append-Only para movimientos_stock y actualización atómica de stock_actual."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obtener_producto_activo(self, producto_id: int) -> Producto | None:
        """Retorna un producto activo por ID o None si no existe o fue desactivado."""
        stmt = select(Producto).where(
            Producto.id == producto_id,
            Producto.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def listar_movimientos_por_producto(
        self, producto_id: int
    ) -> list[MovimientoStock]:
        """Retorna el kardex inmutable del producto ordenado por creado_en DESC, id DESC."""
        stmt = (
            select(MovimientoStock)
            .where(MovimientoStock.producto_id == producto_id)
            .order_by(MovimientoStock.creado_en.desc(), MovimientoStock.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def aplicar_variacion_stock_atomica(
        self, producto_id: int, delta_cantidad: Decimal
    ) -> Decimal | None:
        """Actualiza stock_actual atómicamente garantizando stock_actual + delta >= 0."""
        stmt = (
            update(Producto)
            .where(
                Producto.id == producto_id,
                Producto.eliminado_en.is_(None),
                (Producto.stock_actual + delta_cantidad) >= Decimal("0"),
            )
            .values(
                stock_actual=Producto.stock_actual + delta_cantidad,
                actualizado_en=datetime.now(UTC),
            )
            .returning(Producto.stock_actual)
            .execution_options(synchronize_session=False)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def registrar_movimiento(
        self, movimiento: MovimientoStock
    ) -> MovimientoStock:
        """Inserta un registro inmutable en movimientos_stock y hace flush (Append-Only)."""
        self.db.add(movimiento)
        self.db.flush()
        return movimiento
