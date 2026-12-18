from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Venta(Base):
    """Modelo ORM para la tabla transaccional append-only 'ventas'."""

    __tablename__ = "ventas"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int | None] = mapped_column(
        ForeignKey("clientes.id", ondelete="RESTRICT"), nullable=True
    )
    numero_comprobante: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False
    )
    tipo_comprobante: Mapped[str] = mapped_column(
        String(20), nullable=False, default="Factura B"
    )
    condicion_iva_receptor: Mapped[str] = mapped_column(
        String(50), nullable=False, default="Consumidor Final"
    )
    metodo_pago: Mapped[str] = mapped_column(String(50), nullable=False)
    base_imponible: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    iva_21: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    clave_idempotencia: Mapped[str | None] = mapped_column(
        String(100), unique=True, nullable=True
    )
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    items: Mapped[list["VentaItem"]] = relationship(
        back_populates="venta", lazy="selectin"
    )


class VentaItem(Base):
    """Modelo ORM para el detalle append-only 'venta_items' con precio congelado."""

    __tablename__ = "venta_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    venta_id: Mapped[int] = mapped_column(
        ForeignKey("ventas.id", ondelete="RESTRICT"), nullable=False
    )
    producto_id: Mapped[int] = mapped_column(
        ForeignKey("productos.id", ondelete="RESTRICT"), nullable=False
    )
    cantidad: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    precio_unitario: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    venta: Mapped["Venta"] = relationship(back_populates="items")


class MovimientoStock(Base):
    """Modelo ORM para el historial append-only 'movimientos_stock'."""

    __tablename__ = "movimientos_stock"

    id: Mapped[int] = mapped_column(primary_key=True)
    producto_id: Mapped[int] = mapped_column(
        ForeignKey("productos.id", ondelete="RESTRICT"), nullable=False
    )
    tipo: Mapped[str] = mapped_column(String(20), nullable=False)
    cantidad: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    saldo_resultante: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    venta_id: Mapped[int | None] = mapped_column(
        ForeignKey("ventas.id", ondelete="RESTRICT"), nullable=True
    )
    motivo: Mapped[str] = mapped_column(String(255), nullable=False)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
