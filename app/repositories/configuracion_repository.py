from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.configuracion import ConfiguracionMarca

_REGISTRO_UNICO_ID = 1


class ConfiguracionRepository:
    """Capa de acceso a datos para el registro único (id=1) de configuracion_marca."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obtener_marca(self) -> ConfiguracionMarca | None:
        """Obtiene exclusivamente la fila única id=1 de configuracion_marca."""
        stmt = select(ConfiguracionMarca).where(
            ConfiguracionMarca.id == _REGISTRO_UNICO_ID
        )
        return self.db.scalar(stmt)

    def guardar_marca(self, config: ConfiguracionMarca) -> ConfiguracionMarca:
        """Persiste cambios sobre el registro único id=1 y actualiza actualizado_en."""
        if config.id != _REGISTRO_UNICO_ID:
            raise ValueError("configuracion_marca solo admite el registro único id=1")
        config.actualizado_en = datetime.now(UTC)
        self.db.add(config)
        self.db.flush()
        return config
