from typing import Any

from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.logging import logger
from app.models.insumo import HistorialPrecioInsumo, Insumo
from app.repositories.insumo_repository import InsumoRepository
from app.schemas.insumo import InsumoCreate, InsumoUpdate


class InsumoService:
    """Capa de lógica de negocio, trazabilidad de precios y control ACID para Insumos."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = InsumoRepository(db)

    def listar_insumos(
        self, proveedor_habitual_id: int | None = None
    ) -> list[Insumo]:
        """Retorna el listado de insumos activos."""
        return self.repo.listar_activos(proveedor_habitual_id=proveedor_habitual_id)

    def obtener_insumo(self, insumo_id: int) -> Insumo:
        """Obtiene un insumo activo por ID o lanza MD-CORE-004 (HTTP 404)."""
        insumo = self.repo.obtener_por_id(insumo_id)
        if insumo is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje="El registro solicitado no existe o fue desactivado.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return insumo

    def crear_insumo(self, datos: InsumoCreate) -> Insumo:
        """Crea un insumo y registra su precio inicial en historial_precios_insumo (ACID)."""
        if datos.proveedor_habitual_id is not None:
            proveedor = self.repo.obtener_proveedor_activo(datos.proveedor_habitual_id)
            if proveedor is None:
                raise AppError(
                    codigo="MD-INSU-002",
                    mensaje="El proveedor seleccionado no existe o está inactivo.",
                    status_code=status.HTTP_404_NOT_FOUND,
                )

        if datos.external_id is not None:
            existente = self.repo.obtener_por_external_id(datos.external_id)
            if existente is not None:
                raise AppError(
                    codigo="MD-INSU-001",
                    mensaje="Ya existe un insumo registrado con ese identificador externo.",
                    status_code=status.HTTP_409_CONFLICT,
                )

        nuevo = Insumo(**datos.model_dump())

        try:
            self.repo.crear(nuevo)
            self.repo.registrar_historial_precio(
                HistorialPrecioInsumo(
                    insumo_id=nuevo.id,
                    proveedor_id=nuevo.proveedor_habitual_id,
                    compra_id=None,
                    precio_unitario=nuevo.costo_reposicion,
                )
            )
            self.db.commit()
            self.db.refresh(nuevo)
            logger.info(
                "Insumo creado con historial inicial: id=%s costo=%s",
                nuevo.id,
                nuevo.costo_reposicion,
            )
            return nuevo
        except IntegrityError as exc:
            self.db.rollback()
            logger.warning(
                "Conflicto de integridad al crear insumo external_id=%s",
                datos.external_id,
            )
            raise AppError(
                codigo="MD-INSU-001",
                mensaje="Ya existe un insumo registrado con ese identificador externo.",
                status_code=status.HTTP_409_CONFLICT,
            ) from exc
        except Exception:
            self.db.rollback()
            raise

    def actualizar_insumo(self, insumo_id: int, datos: InsumoUpdate) -> Insumo:
        """Actualiza parcialmente un insumo y registra historial si cambia costo_reposicion (ACID)."""
        insumo = self.obtener_insumo(insumo_id)
        cambios = datos.model_dump(exclude_unset=True)
        if not cambios:
            return insumo

        if (
            "proveedor_habitual_id" in cambios
            and cambios["proveedor_habitual_id"] is not None
            and cambios["proveedor_habitual_id"] != insumo.proveedor_habitual_id
        ):
            proveedor = self.repo.obtener_proveedor_activo(
                cambios["proveedor_habitual_id"]
            )
            if proveedor is None:
                raise AppError(
                    codigo="MD-INSU-002",
                    mensaje="El proveedor seleccionado no existe o está inactivo.",
                    status_code=status.HTTP_404_NOT_FOUND,
                )

        if (
            "external_id" in cambios
            and cambios["external_id"] is not None
            and cambios["external_id"] != insumo.external_id
        ):
            existente = self.repo.obtener_por_external_id(cambios["external_id"])
            if existente is not None and existente.id != insumo.id:
                raise AppError(
                    codigo="MD-INSU-001",
                    mensaje="Ya existe un insumo registrado con ese identificador externo.",
                    status_code=status.HTTP_409_CONFLICT,
                )

        costo_anterior = insumo.costo_reposicion
        costo_cambio = (
            "costo_reposicion" in cambios
            and cambios["costo_reposicion"] != costo_anterior
        )

        for campo, valor in cambios.items():
            setattr(insumo, campo, valor)

        try:
            self.repo.actualizar(insumo)
            if costo_cambio:
                self.repo.registrar_historial_precio(
                    HistorialPrecioInsumo(
                        insumo_id=insumo.id,
                        proveedor_id=insumo.proveedor_habitual_id,
                        compra_id=None,
                        precio_unitario=insumo.costo_reposicion,
                    )
                )
            self.db.commit()
            self.db.refresh(insumo)
            logger.info(
                "Insumo actualizado: id=%s costo_modificado=%s",
                insumo.id,
                costo_cambio,
            )
            return insumo
        except IntegrityError as exc:
            self.db.rollback()
            logger.warning(
                "Conflicto de integridad al actualizar insumo id=%s", insumo_id
            )
            raise AppError(
                codigo="MD-INSU-001",
                mensaje="Ya existe un insumo registrado con ese identificador externo.",
                status_code=status.HTTP_409_CONFLICT,
            ) from exc
        except Exception:
            self.db.rollback()
            raise

    def eliminar_insumo(self, insumo_id: int) -> None:
        """Bloquea baja si está vinculado a recetas activas (MD-INSU-005); sino aplica soft delete."""
        insumo = self.obtener_insumo(insumo_id)

        if self.repo.esta_en_receta_activa(insumo_id):
            raise AppError(
                codigo="MD-INSU-005",
                mensaje="No se puede desactivar el insumo porque está vinculado a recetas activas.",
                status_code=status.HTTP_409_CONFLICT,
            )

        try:
            self.repo.soft_delete(insumo)
            self.db.commit()
            logger.info("Soft delete aplicado al insumo id=%s", insumo_id)
        except Exception:
            self.db.rollback()
            raise

    def listar_historial_por_insumo(self, insumo_id: int) -> list[dict[str, Any]]:
        """Valida que el insumo exista y esté activo y retorna su historial cronológico DESC."""
        self.obtener_insumo(insumo_id)
        return self.repo.listar_historial_por_insumo(insumo_id)

    def listar_historial_por_proveedor(
        self, proveedor_id: int
    ) -> list[dict[str, Any]]:
        """Valida que el proveedor exista y esté activo y retorna su historial cronológico DESC."""
        proveedor = self.repo.obtener_proveedor_activo(proveedor_id)
        if proveedor is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje="El registro solicitado no existe o fue desactivado.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return self.repo.listar_historial_por_proveedor(proveedor_id)
