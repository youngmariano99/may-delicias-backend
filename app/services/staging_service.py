import logging
from decimal import Decimal, InvalidOperation

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.insumo import HistorialPrecioInsumo
from app.models.staging import StagingPrecioProveedor
from app.repositories.staging_repository import StagingRepository
from app.schemas.staging import (
    StagingFilaValidada,
    StagingLoteCreate,
    StagingProcesarItemResponse,
    StagingProcesarResponse,
    StagingResumenResponse,
)

logger = logging.getLogger(__name__)

_DOS_DECIMALES = Decimal("0.01")
_MAX_PRECIO_NUMERIC_12_2 = Decimal("9999999999.99")
_MSG_PRECIO_INVALIDO_LOTE = (
    "Se detectaron filas con precios inválidos en el archivo importado."
)


class StagingService:
    """Lógica de negocio para ingesta cruda y validación de staging_precios_proveedor."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = StagingRepository(db)

    @staticmethod
    def _normalizar_texto(valor: str | None) -> str | None:
        """Aplica TRIM a un campo crudo y convierte cadenas vacías en None."""
        if valor is None:
            return None
        limpio = valor.strip()
        return limpio if limpio else None

    @staticmethod
    def _parsear_precio_decimal(
        precio_raw: str | None,
    ) -> tuple[Decimal | None, str | None]:
        """Aplica TRIM y parsea precio_raw de forma segura a Decimal (sin usar float)."""
        if precio_raw is None:
            return None, "precio_raw es obligatorio."
        limpio = precio_raw.strip()
        if not limpio:
            return None, "precio_raw está vacío."
        try:
            valor = Decimal(limpio)
        except InvalidOperation:
            return None, "precio_raw no es un número Decimal válido."

        if not valor.is_finite():
            return None, "precio_raw debe ser un número finito."
        if valor < Decimal("0"):
            return None, "precio_raw no puede ser negativo."
        if valor > _MAX_PRECIO_NUMERIC_12_2:
            return None, "precio_raw excede el límite permitido (NUMERIC 12,2)."

        normalizado = valor.quantize(_DOS_DECIMALES)
        if valor != normalizado:
            return None, "precio_raw no puede tener más de 2 decimales."
        return normalizado, None

    def validar_fila(self, fila: StagingPrecioProveedor) -> StagingFilaValidada:
        """Normaliza con TRIM y valida cada campo de una fila de staging."""
        external_id_limpio = self._normalizar_texto(fila.external_id_raw)
        nombre_limpio = self._normalizar_texto(fila.nombre_raw)
        proveedor_limpio = self._normalizar_texto(fila.proveedor_raw)

        errores: list[str] = []
        if external_id_limpio is None:
            errores.append("external_id_raw es obligatorio tras aplicar TRIM.")
        if nombre_limpio is None:
            errores.append("nombre_raw es obligatorio tras aplicar TRIM.")

        precio_decimal, error_precio = self._parsear_precio_decimal(fila.precio_raw)
        if error_precio is not None:
            errores.append(error_precio)

        return StagingFilaValidada(
            id=fila.id,
            external_id_raw=fila.external_id_raw,
            external_id_limpio=external_id_limpio,
            nombre_raw=fila.nombre_raw,
            nombre_limpio=nombre_limpio,
            precio_raw=fila.precio_raw,
            precio_decimal=precio_decimal,
            proveedor_raw=fila.proveedor_raw,
            proveedor_limpio=proveedor_limpio,
            es_valida=len(errores) == 0,
            errores=errores,
            cargado_en=fila.cargado_en,
        )

    def _armar_resumen(
        self, filas: list[StagingPrecioProveedor]
    ) -> StagingResumenResponse:
        """Clasifica un listado de filas en válidas y observadas."""
        validas: list[StagingFilaValidada] = []
        observadas: list[StagingFilaValidada] = []
        for fila in filas:
            evaluada = self.validar_fila(fila)
            if evaluada.es_valida:
                validas.append(evaluada)
            else:
                observadas.append(evaluada)

        return StagingResumenResponse(
            total_filas=len(filas),
            total_validas=len(validas),
            total_observadas=len(observadas),
            filas_validas=validas,
            filas_observadas=observadas,
        )

    def ingestar_lote(self, datos: StagingLoteCreate) -> StagingResumenResponse:
        """Persiste filas crudas en VARCHAR dentro de staging y retorna resumen de validación."""
        nuevas_filas = [
            StagingPrecioProveedor(
                external_id_raw=fila.external_id_raw,
                nombre_raw=fila.nombre_raw,
                precio_raw=fila.precio_raw,
                proveedor_raw=fila.proveedor_raw,
            )
            for fila in datos.filas
        ]
        try:
            insertadas = self.repo.crear_lote(nuevas_filas)
            self.db.commit()
            for fila in insertadas:
                self.db.refresh(fila)
        except Exception:
            self.db.rollback()
            raise

        resumen = self._armar_resumen(insertadas)
        logger.info(
            "Lote ingestado en staging_precios_proveedor: total=%s validas=%s observadas=%s",
            resumen.total_filas,
            resumen.total_validas,
            resumen.total_observadas,
        )
        return resumen

    def obtener_resumen_actual(self) -> StagingResumenResponse:
        """Evalúa todas las filas actuales en staging sin modificar la tabla insumos."""
        filas = self.repo.listar_todas()
        return self._armar_resumen(filas)

    def validar_lote_actual(self) -> StagingResumenResponse:
        """Valida el lote en staging y rechaza con 400 MD-INSU-004 si existen filas observadas."""
        resumen = self.obtener_resumen_actual()
        if resumen.total_observadas > 0:
            logger.warning(
                "Validación de lote staging rechazada (%s): %s filas observadas",
                "MD-INSU-004",
                resumen.total_observadas,
            )
            raise AppError(
                codigo="MD-INSU-004",
                mensaje=_MSG_PRECIO_INVALIDO_LOTE,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return resumen

    def procesar_lote(self) -> StagingProcesarResponse:
        """Ejecuta UPSERT ACID por external_id, registra historial de precios y limpia staging."""
        resumen = self.validar_lote_actual()
        if not resumen.filas_validas:
            return StagingProcesarResponse(
                total_procesadas=0,
                creados=0,
                actualizados=0,
                sin_cambios=0,
                historial_registrado=0,
                filas_staging_limpiadas=0,
                detalle=[],
            )

        # Deduplicar por external_id_limpio conservando la última fila del lote (orden id ASC)
        filas_unicas: dict[str, StagingFilaValidada] = {}
        staging_ids: list[int] = []
        for fila in resumen.filas_validas:
            assert fila.external_id_limpio is not None
            staging_ids.append(fila.id)
            filas_unicas[fila.external_id_limpio] = fila

        try:
            proveedores_por_nombre = self.repo.obtener_mapa_proveedores_activos()
            existentes = self.repo.obtener_insumos_por_external_ids(
                list(filas_unicas.keys())
            )

            detalle: list[StagingProcesarItemResponse] = []
            historial_a_insertar: list[HistorialPrecioInsumo] = []
            creados = 0
            actualizados = 0
            sin_cambios = 0

            for ext_id, fila in filas_unicas.items():
                assert fila.nombre_limpio is not None
                assert fila.precio_decimal is not None

                proveedor_id = (
                    proveedores_por_nombre.get(fila.proveedor_limpio.lower())
                    if fila.proveedor_limpio
                    else None
                )
                previo = existentes.get(ext_id)
                costo_anterior = previo["costo_reposicion"] if previo else None

                resultado = self.repo.upsert_insumo(
                    external_id=ext_id,
                    nombre=fila.nombre_limpio,
                    costo_reposicion=fila.precio_decimal,
                    proveedor_habitual_id=proveedor_id,
                )

                insumo_id = int(resultado["id"])
                proveedor_final = resultado["proveedor_habitual_id"]
                costo_nuevo = Decimal(resultado["costo_reposicion"])

                if previo is None:
                    accion = "CREADO"
                    creados += 1
                    historial_a_insertar.append(
                        HistorialPrecioInsumo(
                            insumo_id=insumo_id,
                            proveedor_id=proveedor_final,
                            compra_id=None,
                            precio_unitario=costo_nuevo,
                        )
                    )
                elif costo_anterior != costo_nuevo:
                    accion = "ACTUALIZADO"
                    actualizados += 1
                    historial_a_insertar.append(
                        HistorialPrecioInsumo(
                            insumo_id=insumo_id,
                            proveedor_id=proveedor_final,
                            compra_id=None,
                            precio_unitario=costo_nuevo,
                        )
                    )
                else:
                    accion = "SIN_CAMBIOS"
                    sin_cambios += 1

                detalle.append(
                    StagingProcesarItemResponse(
                        insumo_id=insumo_id,
                        external_id=str(resultado["external_id"]),
                        nombre=str(resultado["nombre"]),
                        proveedor_id=proveedor_final,
                        costo_anterior=costo_anterior,
                        costo_nuevo=costo_nuevo,
                        accion=accion,
                    )
                )

            historial_registrado = self.repo.registrar_historial_precios(
                historial_a_insertar
            )
            filas_limpiadas = self.repo.eliminar_por_ids(staging_ids)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        logger.info(
            "Lote staging procesado vía UPSERT ACID: procesadas=%s creados=%s actualizados=%s sin_cambios=%s historial=%s limpiadas=%s",
            len(detalle),
            creados,
            actualizados,
            sin_cambios,
            historial_registrado,
            filas_limpiadas,
        )
        return StagingProcesarResponse(
            total_procesadas=len(detalle),
            creados=creados,
            actualizados=actualizados,
            sin_cambios=sin_cambios,
            historial_registrado=historial_registrado,
            filas_staging_limpiadas=filas_limpiadas,
            detalle=detalle,
        )
