from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.logging import logger
from app.models.producto import Producto
from app.repositories.producto_repository import ProductoRepository
from app.schemas.producto import ProductoCreate, ProductoUpdate


class RecursoNoEncontradoError(Exception):
    """Excepción de negocio cuando un recurso requerido no existe o está inactivo."""


class ConflictoNegocioError(Exception):
    """Excepción de negocio ante violación de unicidad o regla de conflicto."""


class ProductoService:
    """Capa de lógica de negocio y control transaccional para Productos."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ProductoRepository(db)

    def listar_productos(self) -> list[Producto]:
        """Retorna la lista de productos activos."""
        return self.repo.listar_activos()

    def obtener_producto(self, producto_id: int) -> Producto:
        """Obtiene un producto activo por ID o lanza RecursoNoEncontradoError."""
        producto = self.repo.obtener_por_id(producto_id)
        if producto is None:
            raise RecursoNoEncontradoError(f"Producto con ID {producto_id} no encontrado")
        return producto

    def crear_producto(self, datos: ProductoCreate) -> Producto:
        """Valida reglas de negocio y crea un producto en una transacción ACID."""
        categoria = self.repo.obtener_categoria_activa(datos.categoria_id)
        if categoria is None:
            raise RecursoNoEncontradoError(
                f"Categoría con ID {datos.categoria_id} no encontrada o inactiva"
            )

        producto_existente = self.repo.obtener_por_sku(datos.sku)
        if producto_existente is not None:
            raise ConflictoNegocioError(f"Ya existe un producto activo con el SKU '{datos.sku}'")

        nuevo_producto = Producto(**datos.model_dump())

        try:
            self.repo.crear(nuevo_producto)
            self.db.commit()
            self.db.refresh(nuevo_producto)
            logger.info("Producto creado exitosamente: id=%s sku=%s", nuevo_producto.id, nuevo_producto.sku)
            return nuevo_producto
        except IntegrityError as exc:
            self.db.rollback()
            logger.warning("Conflicto de integridad al crear producto sku=%s: %s", datos.sku, exc)
            raise ConflictoNegocioError(
                f"Conflicto de unicidad: el SKU '{datos.sku}' ya está registrado en el sistema"
            ) from exc
        except Exception:
            self.db.rollback()
            raise

    def actualizar_producto(self, producto_id: int, datos: ProductoUpdate) -> Producto:
        """Valida reglas de negocio y actualiza parcialmente un producto (PATCH)."""
        producto = self.obtener_producto(producto_id)
        cambios = datos.model_dump(exclude_unset=True)

        if not cambios:
            return producto

        if "categoria_id" in cambios and cambios["categoria_id"] != producto.categoria_id:
            categoria = self.repo.obtener_categoria_activa(cambios["categoria_id"])
            if categoria is None:
                raise RecursoNoEncontradoError(
                    f"Categoría con ID {cambios['categoria_id']} no encontrada o inactiva"
                )

        if "sku" in cambios and cambios["sku"] != producto.sku:
            producto_mismo_sku = self.repo.obtener_por_sku(cambios["sku"])
            if producto_mismo_sku is not None and producto_mismo_sku.id != producto.id:
                raise ConflictoNegocioError(
                    f"Ya existe otro producto activo con el SKU '{cambios['sku']}'"
                )

        for campo, valor in cambios.items():
            setattr(producto, campo, valor)

        try:
            self.repo.actualizar(producto)
            self.db.commit()
            self.db.refresh(producto)
            logger.info("Producto actualizado exitosamente: id=%s", producto.id)
            return producto
        except IntegrityError as exc:
            self.db.rollback()
            logger.warning("Conflicto de integridad al actualizar producto id=%s: %s", producto_id, exc)
            raise ConflictoNegocioError(
                "Conflicto de unicidad: el SKU ingresado ya está registrado en el sistema"
            ) from exc
        except Exception:
            self.db.rollback()
            raise

    def eliminar_producto(self, producto_id: int) -> None:
        """Ejecuta soft delete sobre un producto activo dentro de una transacción."""
        producto = self.obtener_producto(producto_id)

        try:
            self.repo.soft_delete(producto)
            self.db.commit()
            logger.info("Soft delete aplicado al producto id=%s", producto_id)
        except Exception:
            self.db.rollback()
            raise
