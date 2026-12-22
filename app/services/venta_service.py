from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.logging import logger
from app.models.venta import MovimientoStock, Venta, VentaItem
from app.repositories.venta_repository import VentaRepository
from app.schemas.venta import VentaCreate, VentaEstadoUpdate
from app.services.costeo_service import CosteoService

_CERO = Decimal("0.00")
_IVA_DIVISOR = Decimal("1.21")
_DOS_DECIMALES = Decimal("0.01")
_COMPROBANTES_CON_IVA = frozenset({"FACTURA_A", "FACTURA_B"})


class VentaService:
    """Capa de lógica de negocio y control transaccional ACID para Pedidos y Ventas."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = VentaRepository(db)
        self.costeo = CosteoService(db)

    @staticmethod
    def _calcular_desglose_fiscal(
        total: Decimal, tipo_comprobante: str
    ) -> tuple[Decimal, Decimal]:
        """Calcula (base_imponible, iva_21) en Decimal: TICKET_X/FACTURA_C = IVA 0; A/B = 21%."""
        if tipo_comprobante in _COMPROBANTES_CON_IVA:
            base_imponible = (total / _IVA_DIVISOR).quantize(
                _DOS_DECIMALES, rounding=ROUND_HALF_UP
            )
            iva_21 = (total - base_imponible).quantize(
                _DOS_DECIMALES, rounding=ROUND_HALF_UP
            )
            return base_imponible, iva_21
        return total, _CERO

    def obtener_venta(self, venta_id: int) -> Venta:
        """Obtiene una venta por su ID o lanza MD-CORE-004 (HTTP 404)."""
        venta = self.repo.obtener_por_id(venta_id)
        if venta is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje="El registro solicitado no existe o fue desactivado.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return venta

    def listar_ventas(
        self,
        *,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        estado_pedido: str | None = None,
        estado_pago: str | None = None,
        cliente_id: int | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[Venta]:
        """Lista pedidos/ventas ordenados por creado_en DESC aplicando filtros opcionales."""
        return self.repo.listar_filtradas(
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            estado_pedido=estado_pedido,
            estado_pago=estado_pago,
            cliente_id=cliente_id,
            skip=skip,
            limit=limit,
        )

    def actualizar_estado_venta(
        self, venta_id: int, datos: VentaEstadoUpdate
    ) -> Venta:
        """Actualiza solo estado_pedido, estado_pago, medio_pago y monto_sena (total inmutable)."""
        venta = self.obtener_venta(venta_id)
        cambios = datos.model_dump(exclude_unset=True)
        if not cambios:
            return venta

        nuevo_estado_pedido = cambios.get("estado_pedido")
        if venta.estado_pedido == "CANCELADO" and nuevo_estado_pedido == "ENTREGADO":
            raise AppError(
                codigo="MD-VENT-007",
                mensaje="Transición de estado de pedido no permitida.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if "monto_sena" in cambios:
            monto_sena = Decimal(cambios["monto_sena"]).quantize(
                _DOS_DECIMALES, rounding=ROUND_HALF_UP
            )
            if monto_sena > venta.total:
                raise AppError(
                    codigo="MD-VENT-004",
                    mensaje="El monto de la seña no puede superar el total del pedido.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            cambios["monto_sena"] = monto_sena

        for campo, valor in cambios.items():
            setattr(venta, campo, valor)

        try:
            self.repo.actualizar_estado(venta)
            self.db.commit()
            self.db.refresh(venta)
            logger.info(
                "Estado de venta actualizado: id=%s estado_pedido=%s estado_pago=%s",
                venta.id,
                venta.estado_pedido,
                venta.estado_pago,
            )
            return venta
        except Exception:
            self.db.rollback()
            raise

    def crear_venta(self, datos: VentaCreate) -> Venta:
        """Registra un pedido/venta en una única transacción ACID con congelamiento histórico."""
        if not datos.items or any(
            not item.cantidad.is_finite() or item.cantidad <= Decimal("0")
            for item in datos.items
        ):
            raise AppError(
                codigo="MD-VENT-002",
                mensaje="El pedido debe incluir al menos un producto con cantidad mayor a cero.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if self.repo.obtener_por_clave_idempotencia(datos.clave_idempotencia) is not None:
            raise AppError(
                codigo="MD-VENT-001",
                mensaje="Este pedido ya fue registrado anteriormente.",
                status_code=status.HTTP_409_CONFLICT,
            )

        if datos.cliente_id is not None:
            if self.repo.obtener_cliente_activo(datos.cliente_id) is None:
                raise AppError(
                    codigo="MD-CLIC-001",
                    mensaje="El cliente seleccionado no existe o fue desactivado.",
                    status_code=status.HTTP_404_NOT_FOUND,
                )

        producto_ids_unicos = sorted({item.producto_id for item in datos.items})
        productos_por_id = self.repo.obtener_productos_activos(producto_ids_unicos)
        if len(productos_por_id) != len(producto_ids_unicos):
            raise AppError(
                codigo="MD-CORE-004",
                mensaje="El registro solicitado no existe o fue desactivado.",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        # Resolver costo vigente determinista desde CosteoService en una sola pasada (sin N+1)
        enriquecidos = {
            prod.id: prod
            for prod in self.costeo.enriquecer_productos(
                [productos_por_id[pid] for pid in producto_ids_unicos]
            )
        }

        try:
            total = _CERO
            items_preparados: list[tuple[int, Decimal, Decimal, Decimal, bool]] = []

            # Ordenamos por producto_id para evitar deadlocks ante transacciones concurrentes
            for item in sorted(datos.items, key=lambda x: x.producto_id):
                producto = productos_por_id[item.producto_id]
                costo_vigente = enriquecidos[item.producto_id].costo_vigente
                costo_congelado = (
                    costo_vigente if costo_vigente is not None else _CERO
                )
                precio_congelado = producto.precio_venta

                if producto.controla_stock:
                    saldo = self.repo.descontar_stock_atomico(
                        producto_id=item.producto_id,
                        cantidad=item.cantidad,
                    )
                    if saldo is None:
                        raise AppError(
                            codigo="MD-VENT-003",
                            mensaje=(
                                "No hay stock suficiente para completar la venta del producto seleccionado."
                            ),
                            status_code=status.HTTP_400_BAD_REQUEST,
                        )

                subtotal = (item.cantidad * precio_congelado).quantize(
                    _DOS_DECIMALES, rounding=ROUND_HALF_UP
                )
                total += subtotal
                items_preparados.append(
                    (
                        item.producto_id,
                        item.cantidad,
                        precio_congelado,
                        costo_congelado,
                        producto.controla_stock,
                    )
                )

            total = total.quantize(_DOS_DECIMALES, rounding=ROUND_HALF_UP)
            monto_sena = datos.monto_sena.quantize(
                _DOS_DECIMALES, rounding=ROUND_HALF_UP
            )
            if monto_sena > total:
                raise AppError(
                    codigo="MD-VENT-004",
                    mensaje="El monto de la seña no puede superar el total del pedido.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )

            base_imponible, iva_21 = self._calcular_desglose_fiscal(
                total, datos.tipo_comprobante
            )

            nueva_venta = Venta(
                clave_idempotencia=datos.clave_idempotencia,
                cliente_id=datos.cliente_id,
                cliente_ocasional_nombre=datos.cliente_ocasional_nombre,
                canal_origen=datos.canal_origen,
                fecha_entrega=datos.fecha_entrega,
                estado_pedido=datos.estado_pedido,
                estado_pago=datos.estado_pago,
                medio_pago=datos.medio_pago,
                monto_sena=monto_sena,
                tipo_comprobante=datos.tipo_comprobante,
                base_imponible=base_imponible,
                iva_21=iva_21,
                total=total,
                observaciones=datos.observaciones,
            )
            self.repo.crear_venta(nueva_venta)

            venta_items: list[VentaItem] = []
            movimientos: list[MovimientoStock] = []

            for (
                producto_id,
                cantidad,
                precio_unitario,
                costo_unitario,
                controla_stock,
            ) in items_preparados:
                venta_items.append(
                    VentaItem(
                        venta_id=nueva_venta.id,
                        producto_id=producto_id,
                        cantidad=cantidad,
                        precio_unitario=precio_unitario,
                        costo_unitario=costo_unitario,
                    )
                )
                if controla_stock:
                    movimientos.append(
                        MovimientoStock(
                            producto_id=producto_id,
                            tipo="SALIDA",
                            cantidad=-cantidad,
                            venta_id=nueva_venta.id,
                            observaciones=f"Venta automática #{nueva_venta.id}",
                        )
                    )

            self.repo.crear_items(venta_items)
            self.repo.crear_movimientos_stock(movimientos)
            self.db.commit()

            venta_confirmada = self.repo.obtener_por_id(nueva_venta.id)
            logger.info(
                "Venta confirmada: id=%s comprobante=%s total=%s movimientos=%s",
                nueva_venta.id,
                datos.tipo_comprobante,
                total,
                len(movimientos),
            )
            return venta_confirmada if venta_confirmada is not None else nueva_venta

        except AppError:
            self.db.rollback()
            raise
        except IntegrityError as exc:
            self.db.rollback()
            logger.warning(
                "Conflicto de integridad al registrar venta clave=%s",
                datos.clave_idempotencia,
            )
            raise AppError(
                codigo="MD-VENT-001",
                mensaje="Este pedido ya fue registrado anteriormente.",
                status_code=status.HTTP_409_CONFLICT,
            ) from exc
        except Exception:
            self.db.rollback()
            raise
