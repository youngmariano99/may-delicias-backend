import logging
from typing import Any

from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.receta import RecetaInsumo
from app.repositories.receta_repository import RecetaRepository
from app.schemas.receta import (
    RecetaInsumoCreate,
    RecetaInsumoResponse,
    RecetaInsumoUpdate,
)

logger = logging.getLogger(__name__)

_MSG_NO_ENCONTRADO = "El registro solicitado no existe o fue desactivado."
_MSG_INSUMO_DUPLICADO = "El insumo ya forma parte de la receta de este producto."


class RecetaService:
    """Lógica de negocio para el armado progresivo de recetas (Nivel 1 y Nivel 2)."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = RecetaRepository(db)

    def _exigir_producto_activo(self, producto_id: int) -> None:
        if self.repo.obtener_producto_activo(producto_id) is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje=_MSG_NO_ENCONTRADO,
                status_code=status.HTTP_404_NOT_FOUND,
            )

    @staticmethod
    def _construir_respuesta(fila: dict[str, Any]) -> RecetaInsumoResponse:
        nivel = 1 if fila["cantidad_tanda"] is None else 2
        return RecetaInsumoResponse(nivel=nivel, **fila)

    def listar_receta(self, producto_id: int) -> list[RecetaInsumoResponse]:
        """Retorna todos los insumos vinculados a un producto activo."""
        self._exigir_producto_activo(producto_id)
        filas = self.repo.listar_por_producto(producto_id)
        return [self._construir_respuesta(fila) for fila in filas]

    def agregar_insumo(
        self, producto_id: int, datos: RecetaInsumoCreate
    ) -> RecetaInsumoResponse:
        """Vincula un insumo a un producto permitiendo Nivel 1 (cantidad_tanda=None)."""
        self._exigir_producto_activo(producto_id)

        if self.repo.obtener_insumo_activo(datos.insumo_id) is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje=_MSG_NO_ENCONTRADO,
                status_code=status.HTTP_404_NOT_FOUND,
            )

        if self.repo.obtener_item(producto_id, datos.insumo_id) is not None:
            raise AppError(
                codigo="MD-PROD-005",
                mensaje=_MSG_INSUMO_DUPLICADO,
                status_code=status.HTTP_409_CONFLICT,
            )

        nuevo = RecetaInsumo(
            producto_id=producto_id,
            insumo_id=datos.insumo_id,
            cantidad_tanda=datos.cantidad_tanda,
            merma_pct=datos.merma_pct,
        )
        try:
            self.repo.crear(nuevo)
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(
                codigo="MD-PROD-005",
                mensaje=_MSG_INSUMO_DUPLICADO,
                status_code=status.HTTP_409_CONFLICT,
            ) from exc
        except Exception:
            self.db.rollback()
            raise

        detallado = self.repo.obtener_item_detallado(producto_id, datos.insumo_id)
        assert detallado is not None
        respuesta = self._construir_respuesta(detallado)
        logger.info(
            "Insumo vinculado a receta: producto_id=%s insumo_id=%s nivel=%s",
            producto_id,
            datos.insumo_id,
            respuesta.nivel,
        )
        return respuesta

    def actualizar_insumo(
        self, producto_id: int, insumo_id: int, datos: RecetaInsumoUpdate
    ) -> RecetaInsumoResponse:
        """Actualiza cantidad_tanda y/o merma_pct (ej. transición de Nivel 1 a Nivel 2)."""
        self._exigir_producto_activo(producto_id)
        item = self.repo.obtener_item(producto_id, insumo_id)
        if item is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje=_MSG_NO_ENCONTRADO,
                status_code=status.HTTP_404_NOT_FOUND,
            )

        cambios = datos.model_dump(exclude_unset=True)
        for campo, valor in cambios.items():
            setattr(item, campo, valor)

        try:
            self.repo.actualizar(item)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        detallado = self.repo.obtener_item_detallado(producto_id, insumo_id)
        assert detallado is not None
        respuesta = self._construir_respuesta(detallado)
        logger.info(
            "Renglón de receta actualizado: producto_id=%s insumo_id=%s nivel=%s",
            producto_id,
            insumo_id,
            respuesta.nivel,
        )
        return respuesta

    def eliminar_insumo(self, producto_id: int, insumo_id: int) -> None:
        """Desvincula un insumo de la receta de un producto activo."""
        self._exigir_producto_activo(producto_id)
        item = self.repo.obtener_item(producto_id, insumo_id)
        if item is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje=_MSG_NO_ENCONTRADO,
                status_code=status.HTTP_404_NOT_FOUND,
            )

        try:
            self.repo.eliminar(item)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        logger.info(
            "Insumo eliminado de receta: producto_id=%s insumo_id=%s",
            producto_id,
            insumo_id,
        )
