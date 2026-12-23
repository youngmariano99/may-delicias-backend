import re
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic_core import PydanticCustomError

_HORA_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_DIAS_SEMANA = frozenset(
    {"lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"}
)
_MSG_HORARIOS_INVALIDOS = "El formato de horarios de apertura y cierre no es válido."


class HorarioDia(BaseModel):
    """Estructura validada de horario de atención para un día de la semana."""

    model_config = ConfigDict(extra="forbid")

    abierto: bool
    apertura: str | None = None
    cierre: str | None = None

    @model_validator(mode="after")
    def validar_rango_horario(self) -> "HorarioDia":
        if self.abierto:
            if (
                self.apertura is None
                or self.cierre is None
                or not _HORA_RE.match(self.apertura)
                or not _HORA_RE.match(self.cierre)
                or self.apertura >= self.cierre
            ):
                raise PydanticCustomError("MD-CONF-002", _MSG_HORARIOS_INVALIDOS)
        else:
            for hora in (self.apertura, self.cierre):
                if hora is not None and not _HORA_RE.match(hora):
                    raise PydanticCustomError("MD-CONF-002", _MSG_HORARIOS_INVALIDOS)
            if (
                self.apertura is not None
                and self.cierre is not None
                and self.apertura >= self.cierre
            ):
                raise PydanticCustomError("MD-CONF-002", _MSG_HORARIOS_INVALIDOS)
        return self


class ConfiguracionMarcaUpdate(BaseModel):
    """DTO para actualizar parcialmente el registro único id=1 de configuracion_marca."""

    model_config = ConfigDict(extra="forbid")

    nombre_negocio: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
        description="Nombre comercial del emprendimiento",
    )
    logo_url: str | None = Field(
        default=None,
        description="Ruta relativa (/assets/...) o URL HTTP/HTTPS del logotipo",
    )
    horarios: dict[str, HorarioDia] | None = Field(
        default=None,
        description="Mapa JSONB de horarios por día (apertura < cierre)",
    )

    @field_validator("nombre_negocio")
    @classmethod
    def validar_nombre(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El nombre del negocio no puede estar vacío")
        return limpio

    @field_validator("logo_url")
    @classmethod
    def validar_logo_url(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = valor.strip()
        if not limpio:
            return None
        if not (
            limpio.startswith("/")
            or limpio.startswith("https://")
            or limpio.startswith("http://")
        ):
            raise ValueError("logo_url debe ser una ruta relativa o URL http(s)")
        return limpio

    @field_validator("horarios")
    @classmethod
    def validar_claves_dias(
        cls, valor: dict[str, HorarioDia] | None
    ) -> dict[str, HorarioDia] | None:
        if valor is None:
            return None
        if any(dia not in _DIAS_SEMANA for dia in valor):
            raise PydanticCustomError("MD-CONF-002", _MSG_HORARIOS_INVALIDOS)
        return valor

    @model_validator(mode="after")
    def validar_campos_no_nulos(self) -> "ConfiguracionMarcaUpdate":
        if "nombre_negocio" in self.model_fields_set and self.nombre_negocio is None:
            raise ValueError("El campo 'nombre_negocio' no puede ser nulo")
        if "horarios" in self.model_fields_set and self.horarios is None:
            raise PydanticCustomError("MD-CONF-002", _MSG_HORARIOS_INVALIDOS)
        return self


class ConfiguracionMarcaResponse(BaseModel):
    """Esquema de respuesta del registro único de configuración de marca (id=1)."""

    id: Literal[1] = 1
    nombre_negocio: str
    logo_url: str | None = None
    horarios: dict[str, Any]
    actualizado_en: datetime

    model_config = ConfigDict(from_attributes=True)
