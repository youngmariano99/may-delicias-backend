from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Insumo(Base):
    """Modelo ORM para la tabla maestra 'insumos' con costo de reposición y soft delete."""

    __tablename__ = "insumos"

    id: Mapped[int] = mapped_column(primary_key=True)
    external_id: Mapped[str | None] = mapped_column(
        String(100), unique=True, nullable=True
    )
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    unidad_medida: Mapped[str] = mapped_column(String(20), nullable=False)
    proveedor_habitual_id: Mapped[int | None] = mapped_column(
        ForeignKey("proveedores.id", ondelete="RESTRICT"), nullable=True
    )
    costo_reposicion: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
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


class HistorialPrecioInsumo(Base):
    """Modelo ORM append-only para 'historial_precios_insumo' (trazabilidad por proveedor)."""

    __tablename__ = "historial_precios_insumo"

    id: Mapped[int] = mapped_column(primary_key=True)
    insumo_id: Mapped[int] = mapped_column(
        ForeignKey("insumos.id", ondelete="RESTRICT"), nullable=False
    )
    proveedor_id: Mapped[int | None] = mapped_column(
        ForeignKey("proveedores.id", ondelete="RESTRICT"), nullable=True
    )
    compra_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    precio_unitario: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    registrado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
