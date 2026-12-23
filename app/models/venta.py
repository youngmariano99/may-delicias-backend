from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Venta(Base):
    """Modelo ORM para la tabla transaccional append-only 'ventas' (TICKET_X + ARCA)."""

    __tablename__ = "ventas"

    id: Mapped[int] = mapped_column(primary_key=True)
    clave_idempotencia: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )
    cliente_id: Mapped[int | None] = mapped_column(
        ForeignKey("clientes.id", ondelete="RESTRICT"), nullable=True
    )
    cliente_ocasional_nombre: Mapped[str | None] = mapped_column(
        String(150), nullable=True
    )
    canal_origen: Mapped[str] = mapped_column(
        String(30), nullable=False, default="WHATSAPP"
    )
    fecha_entrega: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    estado_pedido: Mapped[str] = mapped_column(
        String(20), nullable=False, default="PENDIENTE"
    )
    estado_pago: Mapped[str] = mapped_column(
        String(20), nullable=False, default="PENDIENTE"
    )
    medio_pago: Mapped[str | None] = mapped_column(String(30), nullable=True)
    monto_sena: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    tipo_comprobante: Mapped[str] = mapped_column(
        String(20), nullable=False, default="TICKET_X"
    )
    base_imponible: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    iva_21: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    items: Mapped[list["VentaItem"]] = relationship(
        back_populates="venta", lazy="selectin"
    )


class VentaItem(Base):
    """Modelo ORM append-only 'venta_items' con precio_unitario y costo_unitario congelados."""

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
    costo_unitario: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    venta: Mapped["Venta"] = relationship(back_populates="items")


class MovimientoStock(Base):
    """Modelo ORM para el kardex append-only 'movimientos_stock'."""

    __tablename__ = "movimientos_stock"

    id: Mapped[int] = mapped_column(primary_key=True)
    producto_id: Mapped[int] = mapped_column(
        ForeignKey("productos.id", ondelete="RESTRICT"), nullable=False
    )
    tipo: Mapped[str] = mapped_column(String(20), nullable=False)
    cantidad: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    venta_id: Mapped[int | None] = mapped_column(
        ForeignKey("ventas.id", ondelete="RESTRICT"), nullable=True
    )
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
