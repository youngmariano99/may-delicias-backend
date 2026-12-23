from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ConfiguracionMarca(Base):
    """Modelo ORM para el registro único (id=1) 'configuracion_marca' con horarios JSONB."""

    __tablename__ = "configuracion_marca"
    __table_args__ = (CheckConstraint("id = 1", name="ck_configuracion_marca_id_uno"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    nombre_negocio: Mapped[str] = mapped_column(String(150), nullable=False)
    logo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    horarios: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
