from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.staging import StagingPrecioProveedor


class StagingRepository:
    """Capa de acceso a datos para la tabla auxiliar staging_precios_proveedor."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def listar_todas(self) -> list[StagingPrecioProveedor]:
        """Devuelve todas las filas crudas presentes en staging ordenadas por id."""
        stmt = select(StagingPrecioProveedor).order_by(StagingPrecioProveedor.id.asc())
        return list(self.db.scalars(stmt).all())

    def crear_lote(
        self, filas: list[StagingPrecioProveedor]
    ) -> list[StagingPrecioProveedor]:
        """Inserta un lote de filas crudas en staging_precios_proveedor y hace flush."""
        self.db.add_all(filas)
        self.db.flush()
        return filas
