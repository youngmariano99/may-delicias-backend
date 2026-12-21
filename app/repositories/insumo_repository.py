from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models.insumo import HistorialPrecioInsumo, Insumo
from app.models.proveedor import Proveedor

_HISTORIAL_SELECT_BASE = """
    SELECT
        h.id,
        h.insumo_id,
        i.nombre AS insumo_nombre,
        i.unidad_medida AS insumo_unidad_medida,
        h.proveedor_id,
        p.nombre AS proveedor_nombre,
        h.compra_id,
        c.fecha AS compra_fecha,
        c.descripcion AS compra_descripcion,
        h.precio_unitario,
        h.registrado_en
    FROM historial_precios_insumo h
    INNER JOIN insumos i ON i.id = h.insumo_id
    LEFT JOIN proveedores p ON p.id = h.proveedor_id
    LEFT JOIN compras c ON c.id = h.compra_id
"""


class InsumoRepository:
    """Capa de acceso a datos para Insumo e HistorialPrecioInsumo (SQLAlchemy 2.0)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def listar_activos(
        self, proveedor_habitual_id: int | None = None
    ) -> list[Insumo]:
        """Retorna todos los insumos activos, con filtro opcional por proveedor habitual."""
        stmt = select(Insumo).where(Insumo.eliminado_en.is_(None))
        if proveedor_habitual_id is not None:
            stmt = stmt.where(Insumo.proveedor_habitual_id == proveedor_habitual_id)
        stmt = stmt.order_by(Insumo.nombre.asc(), Insumo.id.asc())
        return list(self.db.scalars(stmt).all())

    def obtener_por_id(self, insumo_id: int) -> Insumo | None:
        """Obtiene un insumo activo por ID o None si no existe o está desactivado."""
        stmt = select(Insumo).where(
            Insumo.id == insumo_id,
            Insumo.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def obtener_por_external_id(self, external_id: str) -> Insumo | None:
        """Obtiene un insumo activo por su external_id único."""
        stmt = select(Insumo).where(
            Insumo.external_id == external_id,
            Insumo.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def obtener_proveedor_activo(self, proveedor_id: int) -> Proveedor | None:
        """Verifica y obtiene un proveedor activo por su ID."""
        stmt = select(Proveedor).where(
            Proveedor.id == proveedor_id,
            Proveedor.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def esta_en_receta_activa(self, insumo_id: int) -> bool:
        """Verifica si el insumo está vinculado a una receta de un producto activo."""
        stmt = text(
            """
            SELECT 1
            FROM receta_insumos ri
            INNER JOIN productos p ON p.id = ri.producto_id
            WHERE ri.insumo_id = :insumo_id
              AND p.eliminado_en IS NULL
            LIMIT 1
            """
        )
        return self.db.execute(stmt, {"insumo_id": insumo_id}).first() is not None

    def crear(self, insumo: Insumo) -> Insumo:
        """Agrega un nuevo insumo a la sesión y ejecuta flush (sin commit)."""
        self.db.add(insumo)
        self.db.flush()
        return insumo

    def actualizar(self, insumo: Insumo) -> Insumo:
        """Registra cambios del insumo y actualiza timestamp actualizado_en."""
        insumo.actualizado_en = datetime.now(UTC)
        self.db.add(insumo)
        self.db.flush()
        return insumo

    def soft_delete(self, insumo: Insumo) -> Insumo:
        """Aplica baja lógica estableciendo eliminado_en UTC (prohibido db.delete)."""
        ahora = datetime.now(UTC)
        insumo.eliminado_en = ahora
        insumo.actualizado_en = ahora
        self.db.add(insumo)
        self.db.flush()
        return insumo

    def registrar_historial_precio(
        self, registro: HistorialPrecioInsumo
    ) -> HistorialPrecioInsumo:
        """Inserta un registro inmutable (append-only) en historial_precios_insumo."""
        self.db.add(registro)
        self.db.flush()
        return registro

    def listar_historial_por_insumo(self, insumo_id: int) -> list[dict[str, Any]]:
        """Retorna el historial cronológico (registrado_en DESC) de precios de un insumo."""
        stmt = text(
            f"""
            {_HISTORIAL_SELECT_BASE}
            WHERE h.insumo_id = :insumo_id
            ORDER BY h.registrado_en DESC, h.id DESC
            """
        )
        rows = self.db.execute(stmt, {"insumo_id": insumo_id}).mappings().all()
        return [dict(row) for row in rows]

    def listar_historial_por_proveedor(
        self, proveedor_id: int
    ) -> list[dict[str, Any]]:
        """Retorna el historial cronológico (registrado_en DESC) de precios de un proveedor."""
        stmt = text(
            f"""
            {_HISTORIAL_SELECT_BASE}
            WHERE h.proveedor_id = :proveedor_id
            ORDER BY h.registrado_en DESC, h.id DESC
            """
        )
        rows = self.db.execute(stmt, {"proveedor_id": proveedor_id}).mappings().all()
        return [dict(row) for row in rows]
