from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Producto(Base):
    """Modelo ORM para la tabla maestra 'productos' con soporte de soft delete."""

    __tablename__ = "productos"

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    categoria_id: Mapped[int] = mapped_column(
        ForeignKey("categorias.id", ondelete="RESTRICT"), nullable=False
    )
    precio_venta: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    costo_unitario_manual: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    rinde_unidades: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 4), nullable=True
    )
    controla_stock: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    stock_actual: Mapped[Decimal] = mapped_column(
        Numeric(12, 4), nullable=False, default=Decimal("0.0000")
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
    eliminado_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
