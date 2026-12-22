from decimal import ROUND_HALF_UP, Decimal

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.logging import logger
from app.models.nota_credito import NotaCredito
from app.repositories.nota_credito_repository import NotaCreditoRepository
from app.schemas.nota_credito import NotaCreditoCreate

_DOS_DECIMALES = Decimal("0.01")


class NotaCreditoService:
    """Lógica de negocio Append-Only y control de saldo ACID para Notas de Crédito."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = NotaCreditoRepository(db)

    def listar_notas_credito(
        self, venta_id: int | None = None
    ) -> list[NotaCredito]:
        """Lista las notas de crédito emitidas (opcionalmente filtradas por venta)."""
        return self.repo.listar(venta_id=venta_id)

    def obtener_nota_credito(self, nota_id: int) -> NotaCredito:
        """Obtiene una nota de crédito por ID o lanza MD-CORE-004 (HTTP 404)."""
        nota = self.repo.obtener_por_id(nota_id)
        if nota is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje="El registro solicitado no existe o fue desactivado.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return nota

    def emitir_nota_credito(self, datos: NotaCreditoCreate) -> NotaCredito:
        """Emite una nota de crédito validando SUM(notas_previas) + monto <= ventas.total (ACID)."""
        monto = datos.monto.quantize(_DOS_DECIMALES, rounding=ROUND_HALF_UP)
        if monto <= Decimal("0.00"):
            raise AppError(
                codigo="MD-CORE-001",
                mensaje="Algunos datos ingresados no son válidos. Revisá los campos marcados.",
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            )

        try:
            venta = self.repo.obtener_venta_bloqueada(datos.venta_id)
            if venta is None:
                raise AppError(
                    codigo="MD-CORE-004",
                    mensaje="El registro solicitado no existe o fue desactivado.",
                    status_code=status.HTTP_404_NOT_FOUND,
                )

            acumulado_previo = self.repo.sumar_notas_por_venta(venta.id)
            if acumulado_previo + monto > venta.total:
                raise AppError(
                    codigo="MD-VENT-006",
                    mensaje="El monto de la nota de crédito supera el saldo disponible de la venta.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )

            nueva = NotaCredito(
                venta_id=venta.id,
                monto=monto,
                motivo=datos.motivo,
            )
            self.repo.crear(nueva)
            self.db.commit()
            self.db.refresh(nueva)
            logger.info(
                "Nota de crédito emitida: id=%s venta_id=%s monto=%s",
                nueva.id,
                nueva.venta_id,
                nueva.monto,
            )
            return nueva
        except AppError:
            self.db.rollback()
            raise
        except Exception:
            self.db.rollback()
            raise
