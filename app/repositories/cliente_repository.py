from datetime import UTC, datetime

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.cliente import Cliente


class ClienteRepository:
    """Capa de acceso a datos para Cliente (SQLAlchemy 2.0, ILIKE parametrizado y Soft Delete)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _escapar_ilike(texto: str) -> str:
        """Escapa comodines SQL (%, _, \\) para búsquedas literales seguras en ILIKE."""
        return (
            texto.replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )

    def listar_activos(
        self,
        *,
        q: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[Cliente]:
        """Retorna clientes activos con búsqueda opcional ILIKE por nombre o whatsapp y paginación."""
        stmt = select(Cliente).where(Cliente.eliminado_en.is_(None))
        if q is not None:
            termino = q.strip()
            if termino:
                patron = f"%{self._escapar_ilike(termino)}%"
                stmt = stmt.where(
                    or_(
                        Cliente.nombre.ilike(patron, escape="\\"),
                        Cliente.whatsapp.ilike(patron, escape="\\"),
                    )
                )
        stmt = (
            stmt.order_by(Cliente.nombre.asc(), Cliente.id.asc())
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def obtener_por_id(self, cliente_id: int) -> Cliente | None:
        """Obtiene un cliente activo por ID o None si no existe o fue desactivado."""
        stmt = select(Cliente).where(
            Cliente.id == cliente_id,
            Cliente.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def crear(self, cliente: Cliente) -> Cliente:
        """Agrega un nuevo cliente a la sesión y ejecuta flush (sin commit)."""
        self.db.add(cliente)
        self.db.flush()
        return cliente

    def actualizar(self, cliente: Cliente) -> Cliente:
        """Registra cambios del cliente y actualiza timestamp actualizado_en."""
        cliente.actualizado_en = datetime.now(UTC)
        self.db.add(cliente)
        self.db.flush()
        return cliente

    def soft_delete(self, cliente: Cliente) -> Cliente:
        """Aplica baja lógica estableciendo eliminado_en UTC (prohibido db.delete)."""
        ahora = datetime.now(UTC)
        cliente.eliminado_en = ahora
        cliente.actualizado_en = ahora
        self.db.add(cliente)
        self.db.flush()
        return cliente
