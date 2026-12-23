from datetime import UTC, date, datetime
from decimal import ROUND_HALF_UP, Decimal

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.logging import logger
from app.models.compra import Compra
from app.models.insumo import HistorialPrecioInsumo
from app.repositories.compra_repository import CompraRepository
from app.schemas.compra import CompraCreate, CompraResponse

_DOS_DECIMALES = Decimal("0.01")


class CompraService:
    """Lógica de negocio Append-Only para Compras y vínculo opcional a historial de precios."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = CompraRepository(db)

    def listar_compras(
        self,
        *,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        proveedor_id: int | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[CompraResponse]:
        """Retorna egresos de compras filtrados por rango de fechas y proveedor (fecha DESC)."""
        filas = self.repo.listar_filtradas(
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            proveedor_id=proveedor_id,
            skip=skip,
            limit=limit,
        )
        return [CompraResponse(**fila) for fila in filas]

    def obtener_compra(self, compra_id: int) -> CompraResponse:
        """Obtiene una compra por ID o lanza MD-CORE-004 (HTTP 404)."""
        fila = self.repo.obtener_por_id(compra_id)
        if fila is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje="El registro solicitado no existe o fue desactivado.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return CompraResponse(**fila)

    def registrar_compra(self, datos: CompraCreate) -> CompraResponse:
        """Registra una compra y, si se informa, actualiza costos de insumos e historial (ACID)."""
        proveedor_nombre: str | None = None
        if datos.proveedor_id is not None:
            proveedor = self.repo.obtener_proveedor_activo(datos.proveedor_id)
            if proveedor is None:
                raise AppError(
                    codigo="MD-INSU-002",
                    mensaje="El proveedor seleccionado no existe o está inactivo.",
                    status_code=status.HTTP_404_NOT_FOUND,
                )
            proveedor_nombre = proveedor.nombre

        monto_total = datos.monto_total.quantize(
            _DOS_DECIMALES, rounding=ROUND_HALF_UP
        )
        fecha_compra = datos.fecha or datetime.now(UTC).date()

        try:
            nueva_compra = Compra(
                fecha=fecha_compra,
                proveedor_id=datos.proveedor_id,
                descripcion=datos.descripcion,
                monto_total=monto_total,
                medio_pago=datos.medio_pago,
            )
            self.repo.crear(nueva_compra)

            precios_actualizados = 0
            for item in datos.actualizaciones_precios:
                insumo = self.repo.obtener_insumo_activo(item.insumo_id)
                if insumo is None:
                    raise AppError(
                        codigo="MD-CORE-004",
                        mensaje="El registro solicitado no existe o fue desactivado.",
                        status_code=status.HTTP_404_NOT_FOUND,
                    )

                precio_norm = item.precio_unitario.quantize(
                    _DOS_DECIMALES, rounding=ROUND_HALF_UP
                )
                self.repo.actualizar_costo_insumo(insumo, precio_norm)
                self.repo.registrar_historial_precio(
                    HistorialPrecioInsumo(
                        insumo_id=insumo.id,
                        proveedor_id=(
                            datos.proveedor_id
                            if datos.proveedor_id is not None
                            else insumo.proveedor_habitual_id
                        ),
                        compra_id=nueva_compra.id,
                        precio_unitario=precio_norm,
                    )
                )
                precios_actualizados += 1

            self.db.commit()
            self.db.refresh(nueva_compra)

            logger.info(
                "Compra registrada: id=%s monto=%s medio=%s precios_actualizados=%s",
                nueva_compra.id,
                nueva_compra.monto_total,
                nueva_compra.medio_pago,
                precios_actualizados,
            )
            return CompraResponse(
                id=nueva_compra.id,
                fecha=nueva_compra.fecha,
                proveedor_id=nueva_compra.proveedor_id,
                proveedor_nombre=proveedor_nombre,
                descripcion=nueva_compra.descripcion,
                monto_total=nueva_compra.monto_total,
                medio_pago=nueva_compra.medio_pago,
                creado_en=nueva_compra.creado_en,
                precios_actualizados=precios_actualizados,
            )
        except AppError:
            self.db.rollback()
            raise
        except Exception:
            self.db.rollback()
            raise
