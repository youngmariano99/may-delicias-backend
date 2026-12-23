from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class StagingPrecioProveedor(Base):
    """Modelo ORM para la tabla auxiliar 'staging_precios_proveedor' (campos crudos VARCHAR)."""

    __tablename__ = "staging_precios_proveedor"

    id: Mapped[int] = mapped_column(primary_key=True)
    external_id_raw: Mapped[str | None] = mapped_column(String(100), nullable=True)
    nombre_raw: Mapped[str | None] = mapped_column(String(255), nullable=True)
    precio_raw: Mapped[str | None] = mapped_column(String(50), nullable=True)
    proveedor_raw: Mapped[str | None] = mapped_column(String(150), nullable=True)
    cargado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
