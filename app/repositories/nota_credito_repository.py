from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.nota_credito import NotaCredito
from app.models.venta import Venta


class NotaCreditoRepository:
    """Repositorio estrictamente Append-Only para notas_credito (sin update ni delete)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obtener_venta_bloqueada(self, venta_id: int) -> Venta | None:
        """Obtiene la venta con bloqueo FOR UPDATE para validar saldo en concurrencia ACID."""
        stmt = select(Venta).where(Venta.id == venta_id).with_for_update()
        return self.db.scalar(stmt)

    def sumar_notas_por_venta(self, venta_id: int) -> Decimal:
        """Retorna la suma exacta en Decimal de todas las notas de crédito previas de la venta."""
        stmt = select(
            func.coalesce(func.sum(NotaCredito.monto), Decimal("0.00"))
        ).where(NotaCredito.venta_id == venta_id)
        total = self.db.scalar(stmt)
        return Decimal(total) if total is not None else Decimal("0.00")

    def listar(self, venta_id: int | None = None) -> list[NotaCredito]:
        """Retorna notas de crédito ordenadas por creado_en DESC, opcionalmente por venta_id."""
        stmt = select(NotaCredito)
        if venta_id is not None:
            stmt = stmt.where(NotaCredito.venta_id == venta_id)
        stmt = stmt.order_by(NotaCredito.creado_en.desc(), NotaCredito.id.desc())
        return list(self.db.scalars(stmt).all())

    def obtener_por_id(self, nota_id: int) -> NotaCredito | None:
        """Obtiene una nota de crédito por su ID."""
        stmt = select(NotaCredito).where(NotaCredito.id == nota_id)
        return self.db.scalar(stmt)

    def crear(self, nota: NotaCredito) -> NotaCredito:
        """Inserta una nueva nota de crédito inmutable en la sesión y hace flush."""
        self.db.add(nota)
        self.db.flush()
        return nota
