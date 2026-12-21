from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.logging import logger
from app.models.categoria import Categoria
from app.repositories.categoria_repository import CategoriaRepository
from app.schemas.categoria import CategoriaCreate, CategoriaUpdate


class CategoriaService:
    """Capa de lógica de negocio y control transaccional para Categorías."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = CategoriaRepository(db)

    def listar_categorias(self) -> list[Categoria]:
        """Retorna el listado de categorías activas."""
        return self.repo.listar_activas()

    def obtener_categoria(self, categoria_id: int) -> Categoria:
        """Obtiene una categoría activa o lanza MD-CORE-004 (HTTP 404)."""
        categoria = self.repo.obtener_por_id(categoria_id)
        if categoria is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje="El registro solicitado no existe o fue desactivado.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return categoria

    def crear_categoria(self, datos: CategoriaCreate) -> Categoria:
        """Valida unicidad de nombre (MD-PROD-003) y crea la categoría en transacción ACID."""
        existente = self.repo.obtener_por_nombre(datos.nombre)
        if existente is not None:
            raise AppError(
                codigo="MD-PROD-003",
                mensaje="Ya existe una categoría con ese nombre.",
                status_code=status.HTTP_409_CONFLICT,
            )

        nueva = Categoria(**datos.model_dump())
        try:
            self.repo.crear(nueva)
            self.db.commit()
            self.db.refresh(nueva)
            logger.info("Categoría creada exitosamente: id=%s", nueva.id)
            return nueva
        except IntegrityError as exc:
            self.db.rollback()
            logger.warning("Conflicto de unicidad al crear categoría nombre=%s", datos.nombre)
            raise AppError(
                codigo="MD-PROD-003",
                mensaje="Ya existe una categoría con ese nombre.",
                status_code=status.HTTP_409_CONFLICT,
            ) from exc
        except Exception:
            self.db.rollback()
            raise

    def actualizar_categoria(
        self, categoria_id: int, datos: CategoriaUpdate
    ) -> Categoria:
        """Actualiza parcialmente una categoría activa validando unicidad de nombre."""
        categoria = self.obtener_categoria(categoria_id)
        cambios = datos.model_dump(exclude_unset=True)
        if not cambios:
            return categoria

        if "nombre" in cambios and cambios["nombre"].lower() != categoria.nombre.lower():
            existente = self.repo.obtener_por_nombre(cambios["nombre"])
            if existente is not None and existente.id != categoria.id:
                raise AppError(
                    codigo="MD-PROD-003",
                    mensaje="Ya existe una categoría con ese nombre.",
                    status_code=status.HTTP_409_CONFLICT,
                )

        for campo, valor in cambios.items():
            setattr(categoria, campo, valor)

        try:
            self.repo.actualizar(categoria)
            self.db.commit()
            self.db.refresh(categoria)
            logger.info("Categoría actualizada exitosamente: id=%s", categoria.id)
            return categoria
        except IntegrityError as exc:
            self.db.rollback()
            logger.warning("Conflicto de unicidad al actualizar categoría id=%s", categoria_id)
            raise AppError(
                codigo="MD-PROD-003",
                mensaje="Ya existe una categoría con ese nombre.",
                status_code=status.HTTP_409_CONFLICT,
            ) from exc
        except Exception:
            self.db.rollback()
            raise

    def eliminar_categoria(self, categoria_id: int) -> None:
        """Bloquea baja si hay productos activos (MD-PROD-004); sino aplica soft delete."""
        categoria = self.obtener_categoria(categoria_id)

        if self.repo.tiene_productos_activos(categoria_id):
            raise AppError(
                codigo="MD-PROD-004",
                mensaje="No se puede desactivar la categoría porque tiene productos activos asociados.",
                status_code=status.HTTP_409_CONFLICT,
            )

        try:
            self.repo.soft_delete(categoria)
            self.db.commit()
            logger.info("Soft delete aplicado a la categoría id=%s", categoria_id)
        except Exception:
            self.db.rollback()
            raise
