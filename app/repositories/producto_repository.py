from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.categoria import Categoria
from app.models.producto import Producto


class ProductoRepository:
    """Capa de acceso a datos para la entidad Producto (SQLAlchemy 2.0)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def listar_activos(self, categoria_id: int | None = None) -> list[Producto]:
        """Retorna todos los productos activos, con filtro opcional por categoría."""
        stmt = select(Producto).where(Producto.eliminado_en.is_(None))
        if categoria_id is not None:
            stmt = stmt.where(Producto.categoria_id == categoria_id)
        stmt = stmt.order_by(Producto.id.asc())
        return list(self.db.scalars(stmt).all())

    def obtener_por_id(self, producto_id: int) -> Producto | None:
        """Obtiene un producto activo por su ID, o None si no existe o está eliminado."""
        stmt = select(Producto).where(
            Producto.id == producto_id,
            Producto.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def obtener_por_sku(self, sku: str) -> Producto | None:
        """Obtiene un producto activo por su SKU, o None si no existe o está eliminado."""
        stmt = select(Producto).where(
            Producto.sku == sku,
            Producto.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def obtener_categoria_activa(self, categoria_id: int) -> Categoria | None:
        """Verifica y obtiene una categoría activa por su ID."""
        stmt = select(Categoria).where(
            Categoria.id == categoria_id,
            Categoria.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def crear(self, producto: Producto) -> Producto:
        """Agrega un nuevo producto a la sesión y hace flush (sin commit)."""
        self.db.add(producto)
        self.db.flush()
        return producto

    def actualizar(self, producto: Producto) -> Producto:
        """Marca los cambios del producto y actualiza actualizado_en (sin commit)."""
        producto.actualizado_en = datetime.now(UTC)
        self.db.add(producto)
        self.db.flush()
        return producto

    def soft_delete(self, producto: Producto) -> Producto:
        """Aplica baja lógica asignando timestamp UTC en eliminado_en (prohibido db.delete)."""
        ahora = datetime.now(UTC)
        producto.eliminado_en = ahora
        producto.actualizado_en = ahora
        self.db.add(producto)
        self.db.flush()
        return producto
