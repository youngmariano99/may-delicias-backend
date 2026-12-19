from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.logging import logger
from app.models.proveedor import Proveedor
from app.repositories.proveedor_repository import ProveedorRepository
from app.schemas.proveedor import ProveedorCreate, ProveedorUpdate


class ProveedorService:
    """Capa de lógica de negocio y control transaccional para Proveedores."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ProveedorRepository(db)

    def listar_proveedores(self) -> list[Proveedor]:
        """Retorna el listado de proveedores activos."""
        return self.repo.listar_activos()

    def obtener_proveedor(self, proveedor_id: int) -> Proveedor:
        """Obtiene un proveedor activo o lanza MD-CORE-004 (HTTP 404)."""
        proveedor = self.repo.obtener_por_id(proveedor_id)
        if proveedor is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje="El registro solicitado no existe o fue desactivado.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return proveedor

    def crear_proveedor(self, datos: ProveedorCreate) -> Proveedor:
        """Crea un nuevo proveedor en transacción ACID."""
        nuevo = Proveedor(**datos.model_dump())
        try:
            self.repo.crear(nuevo)
            self.db.commit()
            self.db.refresh(nuevo)
            logger.info("Proveedor creado exitosamente: id=%s", nuevo.id)
            return nuevo
        except Exception:
            self.db.rollback()
            raise

    def actualizar_proveedor(
        self, proveedor_id: int, datos: ProveedorUpdate
    ) -> Proveedor:
        """Actualiza parcialmente un proveedor activo (PATCH)."""
        proveedor = self.obtener_proveedor(proveedor_id)
        cambios = datos.model_dump(exclude_unset=True)
        if not cambios:
            return proveedor

        for campo, valor in cambios.items():
            setattr(proveedor, campo, valor)

        try:
            self.repo.actualizar(proveedor)
            self.db.commit()
            self.db.refresh(proveedor)
            logger.info("Proveedor actualizado exitosamente: id=%s", proveedor.id)
            return proveedor
        except Exception:
            self.db.rollback()
            raise

    def eliminar_proveedor(self, proveedor_id: int) -> None:
        """Aplica baja lógica (soft delete) a un proveedor activo."""
        proveedor = self.obtener_proveedor(proveedor_id)
        try:
            self.repo.soft_delete(proveedor)
            self.db.commit()
            logger.info("Soft delete aplicado al proveedor id=%s", proveedor_id)
        except Exception:
            self.db.rollback()
            raise
