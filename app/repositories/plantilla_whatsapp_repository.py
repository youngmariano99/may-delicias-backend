from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.cliente import Cliente
from app.models.plantilla_whatsapp import PlantillaWhatsapp
from app.models.producto import Producto
from app.models.venta import Venta, VentaItem


class PlantillaWhatsappRepository:
    """Capa de acceso a datos para plantillas_whatsapp (Soft Delete)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def listar_activas(self, evento: str | None = None) -> list[PlantillaWhatsapp]:
        """Retorna todas las plantillas activas (eliminado_en IS NULL)."""
        stmt = select(PlantillaWhatsapp).where(PlantillaWhatsapp.eliminado_en.is_(None))
        if evento is not None:
            stmt = stmt.where(PlantillaWhatsapp.evento == evento)
        stmt = stmt.order_by(PlantillaWhatsapp.nombre.asc(), PlantillaWhatsapp.id.asc())
        return list(self.db.scalars(stmt).all())

    def obtener_por_id(self, plantilla_id: int) -> PlantillaWhatsapp | None:
        """Obtiene una plantilla activa por ID o None si no existe o fue desactivada."""
        stmt = select(PlantillaWhatsapp).where(
            PlantillaWhatsapp.id == plantilla_id,
            PlantillaWhatsapp.eliminado_en.is_(None),
        )
        return self.db.scalar(stmt)

    def obtener_por_nombre(self, nombre: str) -> PlantillaWhatsapp | None:
        """Busca una plantilla por nombre (case-insensitive) para validar unicidad UNIQUE."""
        stmt = select(PlantillaWhatsapp).where(
            func.lower(PlantillaWhatsapp.nombre) == nombre.strip().lower()
        )
        return self.db.scalar(stmt)

    def obtener_datos_venta_para_render(
        self, venta_id: int
    ) -> dict[str, Any] | None:
        """Obtiene datos de la venta, cliente y detalle de productos para interpolar."""
        cabecera = (
            self.db.execute(
                select(
                    Venta.id,
                    Venta.cliente_ocasional_nombre,
                    Venta.total,
                    Cliente.nombre.label("cliente_nombre"),
                    Cliente.whatsapp.label("cliente_whatsapp"),
                )
                .outerjoin(Cliente, Cliente.id == Venta.cliente_id)
                .where(Venta.id == venta_id)
            )
            .mappings()
            .first()
        )
        if cabecera is None:
            return None

        items = (
            self.db.execute(
                select(VentaItem.cantidad, Producto.nombre.label("producto_nombre"))
                .join(Producto, Producto.id == VentaItem.producto_id)
                .where(VentaItem.venta_id == venta_id)
                .order_by(VentaItem.id.asc())
            )
            .mappings()
            .all()
        )
        return {
            "cliente": (
                cabecera["cliente_nombre"]
                or cabecera["cliente_ocasional_nombre"]
                or "Cliente"
            ),
            "whatsapp": cabecera["cliente_whatsapp"],
            "total": cabecera["total"],
            "items": [dict(i) for i in items],
        }

    def crear(self, plantilla: PlantillaWhatsapp) -> PlantillaWhatsapp:
        """Inserta una nueva plantilla y hace flush (sin commit)."""
        self.db.add(plantilla)
        self.db.flush()
        return plantilla

    def actualizar(self, plantilla: PlantillaWhatsapp) -> PlantillaWhatsapp:
        """Registra modificaciones de la plantilla y actualiza actualizado_en."""
        plantilla.actualizado_en = datetime.now(UTC)
        self.db.add(plantilla)
        self.db.flush()
        return plantilla

    def soft_delete(self, plantilla: PlantillaWhatsapp) -> PlantillaWhatsapp:
        """Aplica baja lógica estableciendo eliminado_en UTC (prohibido db.delete)."""
        ahora = datetime.now(UTC)
        plantilla.eliminado_en = ahora
        plantilla.actualizado_en = ahora
        self.db.add(plantilla)
        self.db.flush()
        return plantilla
