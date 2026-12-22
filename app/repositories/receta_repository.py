from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.insumo import Insumo
from app.models.producto import Producto
from app.models.receta import RecetaInsumo


class RecetaRepository:
    """Capa de acceso a datos para receta_insumos (SQLAlchemy 2.0)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obtener_producto_activo(self, producto_id: int) -> Producto | None:
        """Retorna un producto activo por ID o None si no existe/está desactivado."""
        stmt = select(Producto).where(
            Producto.id == producto_id,
            Producto.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def obtener_insumo_activo(self, insumo_id: int) -> Insumo | None:
        """Retorna un insumo activo por ID o None si no existe/está desactivado."""
        stmt = select(Insumo).where(
            Insumo.id == insumo_id,
            Insumo.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def listar_por_producto(self, producto_id: int) -> list[dict[str, Any]]:
        """Lista los renglones de receta de un producto con datos del insumo."""
        stmt = (
            select(
                RecetaInsumo.id,
                RecetaInsumo.producto_id,
                RecetaInsumo.insumo_id,
                Insumo.nombre.label("insumo_nombre"),
                Insumo.unidad_medida.label("insumo_unidad_medida"),
                Insumo.costo_reposicion.label("insumo_costo_reposicion"),
                RecetaInsumo.cantidad_tanda,
                RecetaInsumo.merma_pct,
                RecetaInsumo.creado_en,
                RecetaInsumo.actualizado_en,
            )
            .join(Insumo, Insumo.id == RecetaInsumo.insumo_id)
            .where(RecetaInsumo.producto_id == producto_id)
            .order_by(RecetaInsumo.id.asc())
        )
        rows = self.db.execute(stmt).mappings().all()
        return [dict(row) for row in rows]

    def listar_por_productos(
        self, producto_ids: list[int]
    ) -> dict[int, list[dict[str, Any]]]:
        """Retorna renglones de receta agrupados por producto_id en una sola consulta."""
        if not producto_ids:
            return {}
        stmt = (
            select(
                RecetaInsumo.producto_id,
                RecetaInsumo.insumo_id,
                RecetaInsumo.cantidad_tanda,
                RecetaInsumo.merma_pct,
                Insumo.costo_reposicion.label("costo_reposicion"),
            )
            .join(Insumo, Insumo.id == RecetaInsumo.insumo_id)
            .where(RecetaInsumo.producto_id.in_(producto_ids))
            .order_by(RecetaInsumo.producto_id.asc(), RecetaInsumo.id.asc())
        )
        agrupado: dict[int, list[dict[str, Any]]] = {pid: [] for pid in producto_ids}
        for row in self.db.execute(stmt).mappings().all():
            agrupado[int(row["producto_id"])].append(dict(row))
        return agrupado

    def listar_productos_activos_por_insumo(self, insumo_id: int) -> list[Producto]:
        """Retorna los productos activos que incluyen el insumo en su receta."""
        stmt = (
            select(Producto)
            .join(RecetaInsumo, RecetaInsumo.producto_id == Producto.id)
            .where(
                RecetaInsumo.insumo_id == insumo_id,
                Producto.eliminado_en.is_(None),
            )
            .order_by(Producto.nombre.asc(), Producto.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def obtener_item(self, producto_id: int, insumo_id: int) -> RecetaInsumo | None:
        """Obtiene el modelo ORM RecetaInsumo por clave compuesta (producto_id, insumo_id)."""
        stmt = select(RecetaInsumo).where(
            RecetaInsumo.producto_id == producto_id,
            RecetaInsumo.insumo_id == insumo_id,
        )
        return self.db.scalar(stmt)

    def obtener_item_detallado(
        self, producto_id: int, insumo_id: int
    ) -> dict[str, Any] | None:
        """Obtiene un renglón de receta enriquecido con datos del insumo."""
        stmt = (
            select(
                RecetaInsumo.id,
                RecetaInsumo.producto_id,
                RecetaInsumo.insumo_id,
                Insumo.nombre.label("insumo_nombre"),
                Insumo.unidad_medida.label("insumo_unidad_medida"),
                Insumo.costo_reposicion.label("insumo_costo_reposicion"),
                RecetaInsumo.cantidad_tanda,
                RecetaInsumo.merma_pct,
                RecetaInsumo.creado_en,
                RecetaInsumo.actualizado_en,
            )
            .join(Insumo, Insumo.id == RecetaInsumo.insumo_id)
            .where(
                RecetaInsumo.producto_id == producto_id,
                RecetaInsumo.insumo_id == insumo_id,
            )
        )
        row = self.db.execute(stmt).mappings().first()
        return dict(row) if row is not None else None

    def crear(self, item: RecetaInsumo) -> RecetaInsumo:
        """Inserta un nuevo renglón de receta y ejecuta flush (sin commit)."""
        self.db.add(item)
        self.db.flush()
        return item

    def actualizar(self, item: RecetaInsumo) -> RecetaInsumo:
        """Actualiza el renglón de receta y refresca actualizado_en."""
        item.actualizado_en = datetime.now(UTC)
        self.db.add(item)
        self.db.flush()
        return item

    def eliminar(self, item: RecetaInsumo) -> None:
        """Elimina la vinculación producto-insumo de receta_insumos."""
        self.db.delete(item)
        self.db.flush()
