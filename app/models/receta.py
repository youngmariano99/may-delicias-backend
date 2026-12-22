from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class RecetaInsumo(Base):
    """Modelo ORM N:M progresivo entre productos e insumos (Nivel 1 sin cantidad, Nivel 2 con merma)."""

    __tablename__ = "receta_insumos"
    __table_args__ = (
        UniqueConstraint(
            "producto_id", "insumo_id", name="uq_receta_insumos_producto_insumo"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    producto_id: Mapped[int] = mapped_column(
        ForeignKey("productos.id", ondelete="RESTRICT"), nullable=False
    )
    insumo_id: Mapped[int] = mapped_column(
        ForeignKey("insumos.id", ondelete="RESTRICT"), nullable=False
    )
    cantidad_tanda: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 4), nullable=True
    )
    merma_pct: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, default=Decimal("0.00")
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
