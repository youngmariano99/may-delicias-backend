from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.categoria import Categoria
from app.models.producto import Producto


class CategoriaRepository:
    """Capa de acceso a datos para Categoria (SQLAlchemy 2.0, Soft Delete)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def listar_activas(self) -> list[Categoria]:
        """Retorna todas las categorías activas ordenadas alfabéticamente."""
        stmt = (
            select(Categoria)
            .where(Categoria.eliminado_en.is_(None))
            .order_by(Categoria.nombre.asc(), Categoria.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def obtener_por_id(self, categoria_id: int) -> Categoria | None:
        """Obtiene una categoría activa por ID o None si no existe o está desactivada."""
        stmt = select(Categoria).where(
            Categoria.id == categoria_id,
            Categoria.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def obtener_por_nombre(self, nombre: str) -> Categoria | None:
        """Busca una categoría activa por nombre (insensible a mayúsculas/minúsculas)."""
        stmt = select(Categoria).where(
            func.lower(Categoria.nombre) == nombre.lower(),
            Categoria.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def tiene_productos_activos(self, categoria_id: int) -> bool:
        """Verifica si existen productos activos asociados a la categoría (ON DELETE RESTRICT lógico)."""
        stmt = (
            select(Producto.id)
            .where(
                Producto.categoria_id == categoria_id,
                Producto.eliminado_en.is_(None),
            )
            .limit(1)
        )
        return self.db.scalar(stmt) is not None

    def crear(self, categoria: Categoria) -> Categoria:
        """Agrega una nueva categoría a la sesión y ejecuta flush (sin commit)."""
        self.db.add(categoria)
        self.db.flush()
        return categoria

    def actualizar(self, categoria: Categoria) -> Categoria:
        """Registra cambios en la categoría y actualiza timestamp actualizado_en."""
        categoria.actualizado_en = datetime.now(UTC)
        self.db.add(categoria)
        self.db.flush()
        return categoria

    def soft_delete(self, categoria: Categoria) -> Categoria:
        """Aplica baja lógica estableciendo eliminado_en UTC (prohibido db.delete)."""
        ahora = datetime.now(UTC)
        categoria.eliminado_en = ahora
        categoria.actualizado_en = ahora
        self.db.add(categoria)
        self.db.flush()
        return categoria
