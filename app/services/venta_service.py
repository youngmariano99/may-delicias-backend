from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.logging import logger
from app.models.venta import MovimientoStock, Venta, VentaItem
from app.repositories.venta_repository import VentaRepository
from app.schemas.venta import VentaCreate
from app.services.producto_service import (
    ConflictoNegocioError,
    RecursoNoEncontradoError,
)


class StockInsuficienteError(Exception):
    """Excepción de negocio cuando no hay stock disponible o el producto está inactivo."""


_PREFIJOS_COMPROBANTE: dict[str, str] = {
    "Factura A": "FA",
    "Factura B": "FB",
    "Factura C": "FC",
    "Ticket": "TK",
}

_IVA_DIVISOR = Decimal("1.21")
_DOS_DECIMALES = Decimal("0.01")


class VentaService:
    """Capa de lógica de negocio y control transaccional ACID para Ventas."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = VentaRepository(db)

    @staticmethod
    def _generar_numero_comprobante(tipo_comprobante: str) -> str:
        """Genera un número de comprobante único con prefijo fiscal y timestamp UTC."""
        prefijo = _PREFIJOS_COMPROBANTE.get(tipo_comprobante, "FB")
        marca_tiempo = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        sufijo = uuid.uuid4().hex[:6].upper()
        return f"{prefijo}-0001-{marca_tiempo}-{sufijo}"

    def obtener_venta(self, venta_id: int) -> Venta:
        """Obtiene una venta por su ID o lanza RecursoNoEncontradoError."""
        venta = self.repo.obtener_por_id(venta_id)
        if venta is None:
            raise RecursoNoEncontradoError(f"Venta con ID {venta_id} no encontrada")
        return venta

    def crear_venta(self, datos: VentaCreate) -> Venta:
        """Registra una venta completa dentro de una única transacción ACID.

        Pasos dentro de la transacción:
        1. Verifica unicidad de clave_idempotencia (409 si ya existe).
        2. Si se informa cliente_id, valida que exista y esté activo (404 si no).
        3. Descuenta stock atómicamente por cada ítem (400 + rollback si falla).
        4. Calcula subtotales, total, base_imponible e iva_21 en Decimal.
        5. Inserta cabecera (flush para obtener venta.id), venta_items con precio
           congelado y movimientos_stock append-only con saldo_resultante real.
        6. Confirma la transacción con commit().
        """
        venta_existente = self.repo.obtener_por_clave_idempotencia(
            datos.clave_idempotencia
        )
        if venta_existente is not None:
            raise ConflictoNegocioError(
                f"Ya existe una venta registrada con la clave de idempotencia '{datos.clave_idempotencia}'"
            )

        if datos.cliente_id is not None:
            cliente = self.repo.obtener_cliente_activo(datos.cliente_id)
            if cliente is None:
                raise RecursoNoEncontradoError(
                    f"Cliente con ID {datos.cliente_id} no encontrado o inactivo"
                )

        numero_comprobante = self._generar_numero_comprobante(datos.tipo_comprobante)

        try:
            total = Decimal("0.00")
            items_preparados: list[tuple[int, Decimal, Decimal, Decimal, Decimal]] = []

            # Ordenamos por producto_id para evitar deadlocks en transacciones concurrentes
            for item in sorted(datos.items, key=lambda x: x.producto_id):
                resultado_stock = self.repo.descontar_stock_atomico(
                    producto_id=item.producto_id,
                    cantidad=item.cantidad,
                )
                if resultado_stock is None:
                    raise StockInsuficienteError(
                        f"Stock insuficiente o producto inactivo para producto_id={item.producto_id}"
                    )

                saldo_resultante, precio_venta = resultado_stock
                subtotal = (item.cantidad * precio_venta).quantize(
                    _DOS_DECIMALES, rounding=ROUND_HALF_UP
                )
                total += subtotal
                items_preparados.append(
                    (
                        item.producto_id,
                        item.cantidad,
                        precio_venta,
                        subtotal,
                        saldo_resultante,
                    )
                )

            total = total.quantize(_DOS_DECIMALES, rounding=ROUND_HALF_UP)
            base_imponible = (total / _IVA_DIVISOR).quantize(
                _DOS_DECIMALES, rounding=ROUND_HALF_UP
            )
            iva_21 = (total - base_imponible).quantize(
                _DOS_DECIMALES, rounding=ROUND_HALF_UP
            )

            nueva_venta = Venta(
                cliente_id=datos.cliente_id,
                numero_comprobante=numero_comprobante,
                tipo_comprobante=datos.tipo_comprobante,
                condicion_iva_receptor=datos.condicion_iva_receptor,
                metodo_pago=datos.metodo_pago,
                base_imponible=base_imponible,
                iva_21=iva_21,
                total=total,
                clave_idempotencia=datos.clave_idempotencia,
                observaciones=datos.observaciones,
            )
            self.repo.crear_venta(nueva_venta)

            venta_items: list[VentaItem] = []
            movimientos: list[MovimientoStock] = []
            motivo_salida = f"Salida por {datos.tipo_comprobante} {numero_comprobante}"

            for (
                producto_id,
                cantidad,
                precio_unitario,
                subtotal,
                saldo_resultante,
            ) in items_preparados:
                venta_items.append(
                    VentaItem(
                        venta_id=nueva_venta.id,
                        producto_id=producto_id,
                        cantidad=cantidad,
                        precio_unitario=precio_unitario,
                        subtotal=subtotal,
                    )
                )
                movimientos.append(
                    MovimientoStock(
                        producto_id=producto_id,
                        tipo="salida",
                        cantidad=cantidad,
                        saldo_resultante=saldo_resultante,
                        venta_id=nueva_venta.id,
                        motivo=motivo_salida,
                    )
                )

            self.repo.crear_items(venta_items)
            self.repo.crear_movimientos_stock(movimientos)
            self.db.commit()

            venta_confirmada = self.repo.obtener_por_id(nueva_venta.id)
            logger.info(
                "Venta confirmada exitosamente: id=%s comprobante=%s total=%s",
                nueva_venta.id,
                numero_comprobante,
                total,
            )
            return venta_confirmada if venta_confirmada is not None else nueva_venta

        except StockInsuficienteError:
            self.db.rollback()
            raise
        except IntegrityError as exc:
            self.db.rollback()
            logger.warning(
                "Conflicto de integridad al registrar venta idempotencia=%s: %s",
                datos.clave_idempotencia,
                exc,
            )
            raise ConflictoNegocioError(
                "Conflicto de unicidad: clave de idempotencia o comprobante duplicado"
            ) from exc
        except Exception:
            self.db.rollback()
            raise
