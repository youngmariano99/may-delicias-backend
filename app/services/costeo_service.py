from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.producto import Producto
from app.repositories.receta_repository import RecetaRepository
from app.schemas.producto import ProductoResponse

_CERO = Decimal("0")
_UNO = Decimal("1")
_CIEN = Decimal("100")
_DOS_DECIMALES = Decimal("0.01")


@dataclass(frozen=True, slots=True)
class ItemRecetaCosteo:
    """Insumo de receta con los datos exactos necesarios para Batch Costing en Decimal."""

    cantidad_tanda: Decimal | None
    merma_pct: Decimal
    costo_reposicion: Decimal


class CosteoService:
    """Motor determinista de Batch Costing y márgenes en Decimal estricto (sin float)."""

    def __init__(self, db: Session | None = None) -> None:
        self.db = db
        self.receta_repo = RecetaRepository(db) if db is not None else None

    @staticmethod
    def calcular_costo_insumo_ajustado(
        cantidad_tanda: Decimal,
        merma_pct: Decimal,
        costo_reposicion: Decimal,
    ) -> Decimal:
        """Calcula (cantidad_tanda / (1 - merma_pct / 100)) * costo_reposicion en Decimal."""
        if merma_pct < _CERO or merma_pct >= _CIEN:
            raise AppError(
                codigo="MD-PROD-006",
                mensaje="La merma debe ser un porcentaje entre 0% y menor a 100%.",
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            )
        factor_aprovechamiento = _UNO - (merma_pct / _CIEN)
        return (cantidad_tanda / factor_aprovechamiento) * costo_reposicion

    @classmethod
    def calcular_costo_vigente(
        cls,
        *,
        rinde_unidades: Decimal | None,
        costo_unitario_manual: Decimal | None,
        items_receta: Sequence[ItemRecetaCosteo],
    ) -> Decimal | None:
        """Resuelve el costo unitario vigente (receta Nivel 2 o fallback a costo manual)."""
        es_receta_nivel_2 = (
            rinde_unidades is not None
            and rinde_unidades > _CERO
            and len(items_receta) > 0
            and all(
                item.cantidad_tanda is not None and item.cantidad_tanda > _CERO
                for item in items_receta
            )
        )
        if not es_receta_nivel_2:
            if costo_unitario_manual is None:
                return None
            return costo_unitario_manual.quantize(_DOS_DECIMALES, rounding=ROUND_HALF_UP)

        assert rinde_unidades is not None
        costo_total_tanda = _CERO
        for item in items_receta:
            assert item.cantidad_tanda is not None
            costo_total_tanda += cls.calcular_costo_insumo_ajustado(
                cantidad_tanda=item.cantidad_tanda,
                merma_pct=item.merma_pct,
                costo_reposicion=item.costo_reposicion,
            )

        return (costo_total_tanda / rinde_unidades).quantize(
            _DOS_DECIMALES, rounding=ROUND_HALF_UP
        )

    @staticmethod
    def calcular_margen_pct(
        precio_venta: Decimal,
        costo_vigente: Decimal | None,
    ) -> Decimal | None:
        """Calcula ((precio_venta - costo_vigente) / precio_venta) * 100 en Decimal."""
        if costo_vigente is None or precio_venta <= _CERO:
            return None
        margen = ((precio_venta - costo_vigente) / precio_venta) * _CIEN
        return margen.quantize(_DOS_DECIMALES, rounding=ROUND_HALF_UP)

    @staticmethod
    def _a_items_costeo(filas: Sequence[dict]) -> list[ItemRecetaCosteo]:
        return [
            ItemRecetaCosteo(
                cantidad_tanda=(
                    Decimal(fila["cantidad_tanda"])
                    if fila["cantidad_tanda"] is not None
                    else None
                ),
                merma_pct=Decimal(fila["merma_pct"]),
                costo_reposicion=Decimal(fila["costo_reposicion"]),
            )
            for fila in filas
        ]

    def enriquecer_producto(
        self,
        producto: Producto,
        items_receta: Sequence[ItemRecetaCosteo] | None = None,
    ) -> ProductoResponse:
        """Construye ProductoResponse incorporando costo_vigente y margen_pct deterministas."""
        if items_receta is None:
            if self.receta_repo is None:
                items: Sequence[ItemRecetaCosteo] = ()
            else:
                filas = self.receta_repo.listar_por_productos([producto.id]).get(
                    producto.id, []
                )
                items = self._a_items_costeo(filas)
        else:
            items = items_receta

        costo_vigente = self.calcular_costo_vigente(
            rinde_unidades=producto.rinde_unidades,
            costo_unitario_manual=producto.costo_unitario_manual,
            items_receta=items,
        )
        margen_pct = self.calcular_margen_pct(
            precio_venta=producto.precio_venta,
            costo_vigente=costo_vigente,
        )
        base = ProductoResponse.model_validate(producto)
        return base.model_copy(
            update={"costo_vigente": costo_vigente, "margen_pct": margen_pct}
        )

    def enriquecer_productos(
        self, productos: Sequence[Producto]
    ) -> list[ProductoResponse]:
        """Enriquece múltiples productos evitando consultas N+1 a receta_insumos."""
        if not productos:
            return []
        if self.receta_repo is None:
            return [self.enriquecer_producto(prod, ()) for prod in productos]

        recetas_por_producto = self.receta_repo.listar_por_productos(
            [prod.id for prod in productos]
        )
        return [
            self.enriquecer_producto(
                prod,
                self._a_items_costeo(recetas_por_producto.get(prod.id, [])),
            )
            for prod in productos
        ]
