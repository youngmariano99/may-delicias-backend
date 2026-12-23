import re
from decimal import ROUND_HALF_UP, Decimal
from urllib.parse import quote

from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.logging import logger
from app.models.plantilla_whatsapp import PlantillaWhatsapp
from app.repositories.plantilla_whatsapp_repository import PlantillaWhatsappRepository
from app.schemas.plantilla_whatsapp import (
    PlantillaRenderRequest,
    PlantillaRenderResponse,
    PlantillaWhatsappCreate,
    PlantillaWhatsappUpdate,
)

_PLACEHOLDER_RE = re.compile(r"\{(cliente|detalle|total)\}")
_NO_DIGITOS_RE = re.compile(r"\D+")
_DOS_DECIMALES = Decimal("0.01")
_MSG_NOMBRE_DUPLICADO = "Ya existe una plantilla de WhatsApp con ese nombre."


class PlantillaWhatsappService:
    """Lógica de negocio para CRUD de plantillas WhatsApp y renderizado seguro de variables."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = PlantillaWhatsappRepository(db)

    @staticmethod
    def _formatear_cantidad(cantidad: Decimal) -> str:
        normalizada = cantidad.normalize()
        return format(normalizada, "f")

    @staticmethod
    def renderizar_contenido(
        contenido: str,
        *,
        cliente: str,
        detalle: str,
        total: Decimal,
    ) -> str:
        """Interpola {cliente}, {detalle} y {total} en una sola pasada (sin str.format)."""
        total_txt = str(total.quantize(_DOS_DECIMALES, rounding=ROUND_HALF_UP))
        reemplazos = {
            "cliente": cliente,
            "detalle": detalle,
            "total": total_txt,
        }
        return _PLACEHOLDER_RE.sub(lambda m: reemplazos[m.group(1)], contenido)

    @staticmethod
    def construir_wa_me_url(mensaje: str, whatsapp: str | None = None) -> str:
        """Construye URL https://wa.me lista para abrir en WhatsApp con texto codificado."""
        texto_codificado = quote(mensaje, safe="")
        digitos = _NO_DIGITOS_RE.sub("", whatsapp) if whatsapp else ""
        if digitos:
            return f"https://wa.me/{digitos}?text={texto_codificado}"
        return f"https://wa.me/?text={texto_codificado}"

    def listar_plantillas(
        self, evento: str | None = None
    ) -> list[PlantillaWhatsapp]:
        """Lista las plantillas de WhatsApp activas."""
        return self.repo.listar_activas(evento=evento)

    def obtener_plantilla(self, plantilla_id: int) -> PlantillaWhatsapp:
        """Obtiene una plantilla activa por ID o lanza MD-CORE-004 (HTTP 404)."""
        plantilla = self.repo.obtener_por_id(plantilla_id)
        if plantilla is None:
            raise AppError(
                codigo="MD-CORE-004",
                mensaje="El registro solicitado no existe o fue desactivado.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return plantilla

    def crear_plantilla(
        self, datos: PlantillaWhatsappCreate
    ) -> PlantillaWhatsapp:
        """Crea una plantilla validando nombre único (409 MD-CONF-001)."""
        if self.repo.obtener_por_nombre(datos.nombre) is not None:
            raise AppError(
                codigo="MD-CONF-001",
                mensaje=_MSG_NOMBRE_DUPLICADO,
                status_code=status.HTTP_409_CONFLICT,
            )

        nueva = PlantillaWhatsapp(**datos.model_dump())
        try:
            self.repo.crear(nueva)
            self.db.commit()
            self.db.refresh(nueva)
            logger.info("Plantilla WhatsApp creada: id=%s nombre=%s", nueva.id, nueva.nombre)
            return nueva
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(
                codigo="MD-CONF-001",
                mensaje=_MSG_NOMBRE_DUPLICADO,
                status_code=status.HTTP_409_CONFLICT,
            ) from exc
        except Exception:
            self.db.rollback()
            raise

    def actualizar_plantilla(
        self, plantilla_id: int, datos: PlantillaWhatsappUpdate
    ) -> PlantillaWhatsapp:
        """Actualiza parcialmente una plantilla activa validando unicidad de nombre."""
        plantilla = self.obtener_plantilla(plantilla_id)
        cambios = datos.model_dump(exclude_unset=True)
        if not cambios:
            return plantilla

        if "nombre" in cambios and cambios["nombre"].lower() != plantilla.nombre.lower():
            existente = self.repo.obtener_por_nombre(cambios["nombre"])
            if existente is not None and existente.id != plantilla.id:
                raise AppError(
                    codigo="MD-CONF-001",
                    mensaje=_MSG_NOMBRE_DUPLICADO,
                    status_code=status.HTTP_409_CONFLICT,
                )

        for campo, valor in cambios.items():
            setattr(plantilla, campo, valor)

        try:
            self.repo.actualizar(plantilla)
            self.db.commit()
            self.db.refresh(plantilla)
            logger.info("Plantilla WhatsApp actualizada: id=%s", plantilla.id)
            return plantilla
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(
                codigo="MD-CONF-001",
                mensaje=_MSG_NOMBRE_DUPLICADO,
                status_code=status.HTTP_409_CONFLICT,
            ) from exc
        except Exception:
            self.db.rollback()
            raise

    def eliminar_plantilla(self, plantilla_id: int) -> None:
        """Aplica baja lógica (soft delete) a una plantilla activa."""
        plantilla = self.obtener_plantilla(plantilla_id)
        try:
            self.repo.soft_delete(plantilla)
            self.db.commit()
            logger.info("Soft delete aplicado a plantilla WhatsApp id=%s", plantilla_id)
        except Exception:
            self.db.rollback()
            raise

    def renderizar_plantilla(
        self, plantilla_id: int, datos: PlantillaRenderRequest
    ) -> PlantillaRenderResponse:
        """Interpola placeholders usando datos de una venta o valores manuales y arma URL wa.me."""
        plantilla = self.obtener_plantilla(plantilla_id)

        cliente = datos.cliente
        detalle = datos.detalle
        total = datos.total
        whatsapp = datos.whatsapp

        if datos.venta_id is not None:
            info_venta = self.repo.obtener_datos_venta_para_render(datos.venta_id)
            if info_venta is None:
                raise AppError(
                    codigo="MD-CORE-004",
                    mensaje="El registro solicitado no existe o fue desactivado.",
                    status_code=status.HTTP_404_NOT_FOUND,
                )
            if cliente is None:
                cliente = str(info_venta["cliente"])
            if whatsapp is None:
                whatsapp = info_venta["whatsapp"]
            if total is None:
                total = Decimal(info_venta["total"])
            if detalle is None:
                detalle = ", ".join(
                    f"{self._formatear_cantidad(Decimal(i['cantidad']))}x {i['producto_nombre']}"
                    for i in info_venta["items"]
                )

        mensaje = self.renderizar_contenido(
            plantilla.contenido,
            cliente=cliente or "Cliente",
            detalle=detalle or "",
            total=total if total is not None else Decimal("0.00"),
        )
        return PlantillaRenderResponse(
            plantilla_id=plantilla.id,
            plantilla_nombre=plantilla.nombre,
            evento=plantilla.evento,
            mensaje_renderizado=mensaje,
            whatsapp_url=self.construir_wa_me_url(mensaje, whatsapp),
        )
