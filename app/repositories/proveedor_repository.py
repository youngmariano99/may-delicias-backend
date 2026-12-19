from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.proveedor import Proveedor


class ProveedorRepository:
    """Capa de acceso a datos para Proveedor (SQLAlchemy 2.0, Soft Delete)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def listar_activos(self) -> list[Proveedor]:
        """Retorna todos los proveedores activos ordenados por nombre."""
        stmt = (
            select(Proveedor)
            .where(Proveedor.eliminado_en.is_(None))
            .order_by(Proveedor.nombre.asc(), Proveedor.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def obtener_por_id(self, proveedor_id: int) -> Proveedor | None:
        """Obtiene un proveedor activo por ID o None si no existe o está desactivado."""
        stmt = select(Proveedor).where(
            Proveedor.id == proveedor_id,
            Proveedor.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def crear(self, proveedor: Proveedor) -> Proveedor:
        """Agrega un nuevo proveedor a la sesión y ejecuta flush (sin commit)."""
        self.db.add(proveedor)
        self.db.flush()
        return proveedor

    def actualizar(self, proveedor: Proveedor) -> Proveedor:
        """Registra cambios del proveedor y actualiza timestamp actualizado_en."""
        proveedor.actualizado_en = datetime.now(UTC)
        self.db.add(proveedor)
        self.db.flush()
        return proveedor

    def soft_delete(self, proveedor: Proveedor) -> Proveedor:
        """Aplica baja lógica estableciendo eliminado_en UTC (prohibido db.delete)."""
        ahora = datetime.now(UTC)
        proveedor.eliminado_en = ahora
        proveedor.actualizado_en = ahora
        self.db.add(proveedor)
        self.db.flush()
        return proveedor
