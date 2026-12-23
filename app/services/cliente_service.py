from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.logging import logger
from app.models.cliente import Cliente
from app.repositories.cliente_repository import ClienteRepository
from app.schemas.cliente import ClienteCreate, ClienteUpdate


class ClienteService:
    """Capa de lógica de negocio y control transaccional para Clientes."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ClienteRepository(db)

    def listar_clientes(
        self,
        *,
        q: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[Cliente]:
        """Retorna el directorio de clientes activos con filtro opcional y paginación."""
        return self.repo.listar_activos(q=q, skip=skip, limit=limit)

    def obtener_cliente(self, cliente_id: int) -> Cliente:
        """Obtiene un cliente activo o lanza MD-CLIC-001 (HTTP 404)."""
        cliente = self.repo.obtener_por_id(cliente_id)
        if cliente is None:
            raise AppError(
                codigo="MD-CLIC-001",
                mensaje="El cliente seleccionado no existe o fue desactivado.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return cliente

    def crear_cliente(self, datos: ClienteCreate) -> Cliente:
        """Crea un nuevo cliente frecuente en transacción ACID."""
        nuevo = Cliente(**datos.model_dump())
        try:
            self.repo.crear(nuevo)
            self.db.commit()
            self.db.refresh(nuevo)
            logger.info("Cliente creado exitosamente: id=%s", nuevo.id)
            return nuevo
        except Exception:
            self.db.rollback()
            raise

    def actualizar_cliente(
        self, cliente_id: int, datos: ClienteUpdate
    ) -> Cliente:
        """Actualiza parcialmente un cliente activo (PATCH)."""
        cliente = self.obtener_cliente(cliente_id)
        cambios = datos.model_dump(exclude_unset=True)
        if not cambios:
            return cliente

        for campo, valor in cambios.items():
            setattr(cliente, campo, valor)

        try:
            self.repo.actualizar(cliente)
            self.db.commit()
            self.db.refresh(cliente)
            logger.info("Cliente actualizado exitosamente: id=%s", cliente.id)
            return cliente
        except Exception:
            self.db.rollback()
            raise

    def eliminar_cliente(self, cliente_id: int) -> None:
        """Aplica baja lógica (soft delete) sin afectar ventas históricas asociadas."""
        cliente = self.obtener_cliente(cliente_id)
        try:
            self.repo.soft_delete(cliente)
            self.db.commit()
            logger.info("Soft delete aplicado al cliente id=%s", cliente_id)
        except Exception:
            self.db.rollback()
            raise
