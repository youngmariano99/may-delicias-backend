from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.logging import logger
from app.models.producto import Producto
from app.repositories.producto_repository import ProductoRepository
from app.schemas.producto import ProductoCreate, ProductoResponse, ProductoUpdate
from app.services.costeo_service import CosteoService


class RecursoNoEncontradoError(Exception):
    """Excepción de negocio legacy conservada para compatibilidad con ventas."""


class ConflictoNegocioError(Exception):
    """Excepción de negocio legacy conservada para compatibilidad con ventas."""


class ProductoService:
    """Capa de lógica de negocio y control transaccional para Productos."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ProductoRepository(db)
        self.costeo = CosteoService(db)

    def _obtener_entidad(self, producto_id: int) -> Producto:
        """Obtiene la entidad ORM activa por ID o lanza MD-CORE-004 (HTTP 404)."""
        producto = self.repo.obtener_por_id(producto_id)
        if producto is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje="El registro solicitado no existe o fue desactivado.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return producto

    def listar_productos(
        self, categoria_id: int | None = None
    ) -> list[ProductoResponse]:
        """Retorna la lista de productos activos con costo_vigente y margen_pct."""
        productos = self.repo.listar_activos(categoria_id=categoria_id)
        return self.costeo.enriquecer_productos(productos)

    def obtener_producto(self, producto_id: int) -> ProductoResponse:
        """Obtiene un producto activo por ID enriquecido con costo_vigente y margen_pct."""
        producto = self._obtener_entidad(producto_id)
        return self.costeo.enriquecer_producto(producto)

    def crear_producto(self, datos: ProductoCreate) -> ProductoResponse:
        """Valida categoría activa (MD-PROD-002), SKU único (MD-PROD-001) y crea en ACID."""
        categoria = self.repo.obtener_categoria_activa(datos.categoria_id)
        if categoria is None:
            raise AppError(
                codigo="MD-PROD-002",
                mensaje="La categoría seleccionada no existe o fue desactivada.",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        producto_existente = self.repo.obtener_por_sku(datos.sku)
        if producto_existente is not None:
            raise AppError(
                codigo="MD-PROD-001",
                mensaje="Ya existe un producto registrado con ese código SKU.",
                status_code=status.HTTP_409_CONFLICT,
            )

        nuevo_producto = Producto(**datos.model_dump())

        try:
            self.repo.crear(nuevo_producto)
            self.db.commit()
            self.db.refresh(nuevo_producto)
            logger.info(
                "Producto creado exitosamente: id=%s sku=%s",
                nuevo_producto.id,
                nuevo_producto.sku,
            )
            return self.costeo.enriquecer_producto(nuevo_producto, ())
        except IntegrityError as exc:
            self.db.rollback()
            logger.warning("Conflicto de integridad al crear producto sku=%s", datos.sku)
            raise AppError(
                codigo="MD-PROD-001",
                mensaje="Ya existe un producto registrado con ese código SKU.",
                status_code=status.HTTP_409_CONFLICT,
            ) from exc
        except Exception:
            self.db.rollback()
            raise

    def actualizar_producto(
        self, producto_id: int, datos: ProductoUpdate
    ) -> ProductoResponse:
        """Valida reglas de negocio y actualiza parcialmente un producto (PATCH)."""
        producto = self._obtener_entidad(producto_id)
        cambios = datos.model_dump(exclude_unset=True)

        if not cambios:
            return self.costeo.enriquecer_producto(producto)

        if (
            "categoria_id" in cambios
            and cambios["categoria_id"] != producto.categoria_id
        ):
            categoria = self.repo.obtener_categoria_activa(cambios["categoria_id"])
            if categoria is None:
                raise AppError(
                    codigo="MD-PROD-002",
                    mensaje="La categoría seleccionada no existe o fue desactivada.",
                    status_code=status.HTTP_404_NOT_FOUND,
                )

        if "sku" in cambios and cambios["sku"] != producto.sku:
            producto_mismo_sku = self.repo.obtener_por_sku(cambios["sku"])
            if producto_mismo_sku is not None and producto_mismo_sku.id != producto.id:
                raise AppError(
                    codigo="MD-PROD-001",
                    mensaje="Ya existe un producto registrado con ese código SKU.",
                    status_code=status.HTTP_409_CONFLICT,
                )

        for campo, valor in cambios.items():
            setattr(producto, campo, valor)

        try:
            self.repo.actualizar(producto)
            self.db.commit()
            self.db.refresh(producto)
            logger.info("Producto actualizado exitosamente: id=%s", producto.id)
            return self.costeo.enriquecer_producto(producto)
        except IntegrityError as exc:
            self.db.rollback()
            logger.warning(
                "Conflicto de integridad al actualizar producto id=%s", producto_id
            )
            raise AppError(
                codigo="MD-PROD-001",
                mensaje="Ya existe un producto registrado con ese código SKU.",
                status_code=status.HTTP_409_CONFLICT,
            ) from exc
        except Exception:
            self.db.rollback()
            raise

    def eliminar_producto(self, producto_id: int) -> None:
        """Ejecuta soft delete sobre un producto activo dentro de una transacción."""
        producto = self._obtener_entidad(producto_id)

        try:
            self.repo.soft_delete(producto)
            self.db.commit()
            logger.info("Soft delete aplicado al producto id=%s", producto_id)
        except Exception:
            self.db.rollback()
            raise
