from decimal import Decimal

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.logging import logger
from app.models.venta import MovimientoStock
from app.repositories.stock_repository import StockRepository
from app.schemas.stock import MovimientoStockCreate, MovimientoStockResponse


class StockService:
    """Lógica de negocio ACID y kardex inmutable (Append-Only) para Stock."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = StockRepository(db)

    def listar_movimientos_producto(
        self, producto_id: int
    ) -> list[MovimientoStock]:
        """Lista los movimientos del kardex de un producto activo ordenados por creado_en DESC."""
        if self.repo.obtener_producto_activo(producto_id) is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje="El registro solicitado no existe o fue desactivado.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return self.repo.listar_movimientos_por_producto(producto_id)

    def registrar_movimiento(
        self, datos: MovimientoStockCreate
    ) -> MovimientoStockResponse:
        """Registra ENTRADA o AJUSTE actualizando stock_actual atómicamente en ACID."""
        if datos.cantidad == Decimal("0"):
            raise AppError(
                codigo="MD-STCK-001",
                mensaje="La cantidad del movimiento de stock no puede ser cero.",
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            )

        if self.repo.obtener_producto_activo(datos.producto_id) is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje="El registro solicitado no existe o fue desactivado.",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        try:
            saldo_resultante = self.repo.aplicar_variacion_stock_atomica(
                producto_id=datos.producto_id,
                delta_cantidad=datos.cantidad,
            )
            if saldo_resultante is None:
                raise AppError(
                    codigo="MD-STCK-002",
                    mensaje="El ajuste solicitado dejaría el stock del producto en valor negativo.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )

            movimiento = MovimientoStock(
                producto_id=datos.producto_id,
                tipo=datos.tipo,
                cantidad=datos.cantidad,
                venta_id=None,
                observaciones=datos.observaciones,
            )
            self.repo.registrar_movimiento(movimiento)
            self.db.commit()
            self.db.refresh(movimiento)

            logger.info(
                "Movimiento de stock registrado: id=%s producto_id=%s tipo=%s cantidad=%s saldo=%s",
                movimiento.id,
                movimiento.producto_id,
                movimiento.tipo,
                movimiento.cantidad,
                saldo_resultante,
            )
            base = MovimientoStockResponse.model_validate(movimiento)
            return base.model_copy(
                update={"stock_actual_resultante": Decimal(saldo_resultante)}
            )
        except AppError:
            self.db.rollback()
            raise
        except Exception:
            self.db.rollback()
            raise
