from decimal import Decimal
from typing import Any

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from app.models.insumo import HistorialPrecioInsumo, Insumo
from app.models.proveedor import Proveedor
from app.models.staging import StagingPrecioProveedor

_UPSERT_INSUMO_SQL = text(
    """
    INSERT INTO insumos (
        external_id,
        nombre,
        unidad_medida,
        proveedor_habitual_id,
        costo_reposicion,
        creado_en,
        actualizado_en
    )
    VALUES (
        :external_id,
        :nombre,
        :unidad_medida,
        :proveedor_habitual_id,
        :costo_reposicion,
        NOW(),
        NOW()
    )
    ON CONFLICT (external_id) DO UPDATE SET
        nombre = EXCLUDED.nombre,
        costo_reposicion = EXCLUDED.costo_reposicion,
        proveedor_habitual_id = COALESCE(
            EXCLUDED.proveedor_habitual_id,
            insumos.proveedor_habitual_id
        ),
        actualizado_en = NOW()
    RETURNING
        id,
        external_id,
        nombre,
        proveedor_habitual_id,
        costo_reposicion
    """
)


class StagingRepository:
    """Capa de acceso a datos para staging_precios_proveedor y su proceso UPSERT."""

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

    def obtener_mapa_proveedores_activos(self) -> dict[str, int]:
        """Retorna un mapa {nombre_normalizado_lower: proveedor_id} de proveedores activos."""
        stmt = select(Proveedor.id, Proveedor.nombre).where(
            Proveedor.eliminado_en.is_(None)
        )
        filas = self.db.execute(stmt).all()
        return {nombre.strip().lower(): prov_id for prov_id, nombre in filas}

    def obtener_insumos_por_external_ids(
        self, external_ids: list[str]
    ) -> dict[str, dict[str, Any]]:
        """Obtiene estado previo de insumos por external_id (bloqueo FOR UPDATE en ACID)."""
        if not external_ids:
            return {}
        stmt = (
            select(
                Insumo.id,
                Insumo.external_id,
                Insumo.costo_reposicion,
                Insumo.proveedor_habitual_id,
            )
            .where(Insumo.external_id.in_(external_ids))
            .with_for_update()
        )
        rows = self.db.execute(stmt).mappings().all()
        return {
            str(row["external_id"]): {
                "id": int(row["id"]),
                "costo_reposicion": Decimal(row["costo_reposicion"]),
                "proveedor_habitual_id": row["proveedor_habitual_id"],
            }
            for row in rows
        }

    def upsert_insumo(
        self,
        *,
        external_id: str,
        nombre: str,
        costo_reposicion: Decimal,
        proveedor_habitual_id: int | None,
        unidad_medida_default: str = "unidad",
    ) -> dict[str, Any]:
        """Ejecuta INSERT ... ON CONFLICT (external_id) DO UPDATE en PostgreSQL."""
        row = (
            self.db.execute(
                _UPSERT_INSUMO_SQL,
                {
                    "external_id": external_id,
                    "nombre": nombre,
                    "unidad_medida": unidad_medida_default,
                    "proveedor_habitual_id": proveedor_habitual_id,
                    "costo_reposicion": costo_reposicion,
                },
            )
            .mappings()
            .one()
        )
        return dict(row)

    def registrar_historial_precios(
        self, registros: list[HistorialPrecioInsumo]
    ) -> int:
        """Inserta variaciones de precios en historial_precios_insumo (append-only)."""
        if not registros:
            return 0
        self.db.add_all(registros)
        self.db.flush()
        return len(registros)

    def eliminar_por_ids(self, staging_ids: list[int]) -> int:
        """Limpia las filas procesadas de staging_precios_proveedor por sus IDs."""
        if not staging_ids:
            return 0
        stmt = delete(StagingPrecioProveedor).where(
            StagingPrecioProveedor.id.in_(staging_ids)
        )
        result = self.db.execute(stmt)
        return int(result.rowcount or 0)
