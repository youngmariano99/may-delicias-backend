from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.logging import logger
from app.models.configuracion import ConfiguracionMarca
from app.repositories.configuracion_repository import ConfiguracionRepository
from app.schemas.configuracion import ConfiguracionMarcaUpdate


class ConfiguracionService:
    """Lógica de negocio para lectura y actualización del registro único de marca (id=1)."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ConfiguracionRepository(db)

    def obtener_marca(self) -> ConfiguracionMarca:
        """Retorna el registro único id=1 de configuracion_marca o 404 MD-CORE-004."""
        config = self.repo.obtener_marca()
        if config is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje="El registro solicitado no existe o fue desactivado.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return config

    def actualizar_marca(
        self, datos: ConfiguracionMarcaUpdate
    ) -> ConfiguracionMarca:
        """Actualiza parcialmente la fila única id=1 manteniendo integridad del JSONB horarios."""
        config = self.obtener_marca()
        cambios = datos.model_dump(exclude_unset=True)
        if not cambios:
            return config

        if "nombre_negocio" in cambios:
            config.nombre_negocio = cambios["nombre_negocio"]
        if "logo_url" in cambios:
            config.logo_url = cambios["logo_url"]
        if "horarios" in cambios and datos.horarios is not None:
            config.horarios = {
                dia: horario.model_dump(exclude_none=True)
                for dia, horario in datos.horarios.items()
            }

        try:
            self.repo.guardar_marca(config)
            self.db.commit()
            self.db.refresh(config)
            logger.info(
                "Configuración de marca actualizada: nombre_negocio=%s",
                config.nombre_negocio,
            )
            return config
        except Exception:
            self.db.rollback()
            raise
