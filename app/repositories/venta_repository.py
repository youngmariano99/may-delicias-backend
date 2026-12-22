from decimal import Decimal

from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.models.cliente import Cliente
from app.models.producto import Producto
from app.models.venta import MovimientoStock, Venta, VentaItem


class VentaRepository:
    """Capa de acceso a datos para Ventas, VentaItems y Movimientos de Stock."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obtener_por_clave_idempotencia(self, clave: str) -> Venta | None:
        """Busca una venta existente por su clave de idempotencia única."""
        stmt = (
            select(Venta)
            .options(selectinload(Venta.items))
            .where(Venta.clave_idempotencia == clave)
        )
        return self.db.scalar(stmt)

    def obtener_por_id(self, venta_id: int) -> Venta | None:
        """Obtiene una venta por su ID cargando sus ítems asociados."""
        stmt = (
            select(Venta)
            .options(selectinload(Venta.items))
            .where(Venta.id == venta_id)
        )
        return self.db.scalar(stmt)

    def obtener_cliente_activo(self, cliente_id: int) -> Cliente | None:
        """Obtiene un cliente activo (no eliminado lógicamente) por ID."""
        stmt = select(Cliente).where(
            Cliente.id == cliente_id,
            Cliente.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def obtener_productos_activos(
        self, producto_ids: list[int]
    ) -> dict[int, Producto]:
        """Carga los productos activos requeridos para la venta en una sola consulta."""
        if not producto_ids:
            return {}
        stmt = select(Producto).where(
            Producto.id.in_(producto_ids),
            Producto.eliminado_en.is_(None),
        )
        return {prod.id: prod for prod in self.db.scalars(stmt).all()}

    def descontar_stock_atomico(
        self, producto_id: int, cantidad: Decimal
    ) -> Decimal | None:
        """Descuenta stock atómicamente solo cuando existe stock suficiente (>= cantidad)."""
        stmt = (
            update(Producto)
            .where(
                Producto.id == producto_id,
                Producto.eliminado_en.is_(None),
                Producto.controla_stock.is_(True),
                Producto.stock_actual >= cantidad,
            )
            .values(stock_actual=Producto.stock_actual - cantidad)
            .returning(Producto.stock_actual)
            .execution_options(synchronize_session=False)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def crear_venta(self, venta: Venta) -> Venta:
        """Inserta la cabecera de la venta en la sesión y hace flush para obtener su ID."""
        self.db.add(venta)
        self.db.flush()
        return venta

    def crear_items(self, items: list[VentaItem]) -> list[VentaItem]:
        """Inserta el lote de ítems de la venta y hace flush."""
        self.db.add_all(items)
        self.db.flush()
        return items

    def crear_movimientos_stock(
        self, movimientos: list[MovimientoStock]
    ) -> list[MovimientoStock]:
        """Inserta el lote de movimientos de stock append-only y hace flush."""
        if not movimientos:
            return []
        self.db.add_all(movimientos)
        self.db.flush()
        return movimientos
