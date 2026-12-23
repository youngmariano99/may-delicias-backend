from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.compra import Compra
from app.models.insumo import HistorialPrecioInsumo, Insumo
from app.models.proveedor import Proveedor


class CompraRepository:
    """Repositorio Append-Only para compras (sin update ni delete sobre compras)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def listar_filtradas(
        self,
        *,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        proveedor_id: int | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Retorna compras ordenadas por fecha DESC, id DESC con nombre de proveedor."""
        stmt = (
            select(
                Compra.id,
                Compra.fecha,
                Compra.proveedor_id,
                Proveedor.nombre.label("proveedor_nombre"),
                Compra.descripcion,
                Compra.monto_total,
                Compra.medio_pago,
                Compra.creado_en,
            )
            .outerjoin(Proveedor, Proveedor.id == Compra.proveedor_id)
        )
        if fecha_desde is not None:
            stmt = stmt.where(Compra.fecha >= fecha_desde)
        if fecha_hasta is not None:
            stmt = stmt.where(Compra.fecha <= fecha_hasta)
        if proveedor_id is not None:
            stmt = stmt.where(Compra.proveedor_id == proveedor_id)

        stmt = (
            stmt.order_by(Compra.fecha.desc(), Compra.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return [dict(row) for row in self.db.execute(stmt).mappings().all()]

    def obtener_por_id(self, compra_id: int) -> dict[str, Any] | None:
        """Obtiene una compra por ID junto al nombre del proveedor si existe."""
        stmt = (
            select(
                Compra.id,
                Compra.fecha,
                Compra.proveedor_id,
                Proveedor.nombre.label("proveedor_nombre"),
                Compra.descripcion,
                Compra.monto_total,
                Compra.medio_pago,
                Compra.creado_en,
            )
            .outerjoin(Proveedor, Proveedor.id == Compra.proveedor_id)
            .where(Compra.id == compra_id)
        )
        row = self.db.execute(stmt).mappings().first()
        return dict(row) if row is not None else None

    def obtener_proveedor_activo(self, proveedor_id: int) -> Proveedor | None:
        """Verifica que el proveedor exista y esté activo (eliminado_en IS NULL)."""
        stmt = select(Proveedor).where(
            Proveedor.id == proveedor_id,
            Proveedor.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def obtener_insumo_activo(self, insumo_id: int) -> Insumo | None:
        """Verifica que el insumo exista y esté activo (eliminado_en IS NULL)."""
        stmt = select(Insumo).where(
            Insumo.id == insumo_id,
            Insumo.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def crear(self, compra: Compra) -> Compra:
        """Inserta una nueva compra en la sesión y ejecuta flush para obtener su ID."""
        self.db.add(compra)
        self.db.flush()
        return compra

    def actualizar_costo_insumo(
        self, insumo: Insumo, nuevo_costo: Decimal
    ) -> Insumo:
        """Actualiza costo_reposicion y actualizado_en de un insumo vinculado."""
        insumo.costo_reposicion = nuevo_costo
        insumo.actualizado_en = datetime.now(UTC)
        self.db.add(insumo)
        self.db.flush()
        return insumo

    def registrar_historial_precio(
        self, registro: HistorialPrecioInsumo
    ) -> HistorialPrecioInsumo:
        """Inserta un registro inmutable en historial_precios_insumo con compra_id."""
        self.db.add(registro)
        self.db.flush()
        return registro
