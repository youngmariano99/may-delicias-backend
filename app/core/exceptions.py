from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.core.logging import logger, request_id_ctx


class AppError(Exception):
    """Excepción base de dominio con código estandarizado del catálogo ERRORS.md."""

    def __init__(
        self,
        codigo: str,
        mensaje: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
    ) -> None:
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje
        self.status_code = status_code


def construir_respuesta_error(
    *,
    codigo: str,
    mensaje: str,
    status_code: int,
    request_id: str | None = None,
    campos: list[dict[str, str]] | None = None,
    extra: dict[str, Any] | None = None,
) -> JSONResponse:
    """Construye una respuesta JSON de error sanitizada (OWASP) con formato MD-XXXX-NNN."""
    req_id = request_id or request_id_ctx.get()
    error_payload: dict[str, Any] = {
        "codigo": codigo,
        "mensaje": mensaje,
        "request_id": req_id,
    }
    if campos:
        error_payload["campos"] = campos

    body: dict[str, Any] = {"error": error_payload}
    if extra:
        body.update(extra)

    return JSONResponse(status_code=status_code, content=body)


def _extraer_campos_invalidos(errors: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Extrae únicamente ubicación y tipo/motivo sin exponer valores crudos de entrada."""
    campos: list[dict[str, str]] = []
    for err in errors:
        loc = ".".join(str(part) for part in err.get("loc", ()))
        campos.append(
            {
                "campo": loc or "request",
                "motivo": str(err.get("msg", "Valor inválido")),
            }
        )
    return campos


def _resolver_codigo_validacion(errors: list[dict[str, Any]]) -> tuple[str, str]:
    """Usa el código de dominio MD-XXXX-NNN si Pydantic emitió un PydanticCustomError."""
    for err in errors:
        err_type = str(err.get("type", ""))
        if err_type.startswith("MD-"):
            return err_type, str(err.get("msg", "Algunos datos ingresados no son válidos."))
    return (
        "MD-CORE-001",
        "Algunos datos ingresados no son válidos. Revisá los campos marcados.",
    )


def _obtener_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", None) or request_id_ctx.get()


def registrar_exception_handlers(app: FastAPI) -> None:
    """Registra manejadores globales de excepciones estandarizados según docs/ERRORS.md."""

    @app.exception_handler(AppError)
    async def manejar_app_error(request: Request, exc: AppError) -> JSONResponse:
        req_id = _obtener_request_id(request)
        logger.warning(
            "Error de dominio %s (%s) en %s %s",
            exc.codigo,
            exc.status_code,
            request.method,
            request.url.path,
        )
        return construir_respuesta_error(
            codigo=exc.codigo,
            mensaje=exc.mensaje,
            status_code=exc.status_code,
            request_id=req_id,
        )

    @app.exception_handler(RequestValidationError)
    async def manejar_request_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        req_id = _obtener_request_id(request)
        raw_errors = list(exc.errors())
        codigo, mensaje = _resolver_codigo_validacion(raw_errors)
        campos = _extraer_campos_invalidos(raw_errors)
        logger.warning(
            "Error de validación %s en %s %s (%d campos inválidos)",
            codigo,
            request.method,
            request.url.path,
            len(campos),
        )
        return construir_respuesta_error(
            codigo=codigo,
            mensaje=mensaje,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            request_id=req_id,
            campos=campos,
        )

    @app.exception_handler(ValidationError)
    async def manejar_pydantic_validation_error(
        request: Request, exc: ValidationError
    ) -> JSONResponse:
        req_id = _obtener_request_id(request)
        raw_errors = list(exc.errors())
        codigo, mensaje = _resolver_codigo_validacion(raw_errors)
        campos = _extraer_campos_invalidos(raw_errors)
        logger.warning(
            "Error de validación Pydantic %s en %s %s (%d campos inválidos)",
            codigo,
            request.method,
            request.url.path,
            len(campos),
        )
        return construir_respuesta_error(
            codigo=codigo,
            mensaje=mensaje,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            request_id=req_id,
            campos=campos,
        )

    @app.exception_handler(Exception)
    async def manejar_excepcion_no_controlada(
        request: Request, exc: Exception
    ) -> JSONResponse:
        req_id = _obtener_request_id(request)
        logger.exception(
            "Excepción no controlada MD-CORE-003 en %s %s: %s",
            request.method,
            request.url.path,
            type(exc).__name__,
        )
        return construir_respuesta_error(
            codigo="MD-CORE-003",
            mensaje="Ocurrió un error inesperado al procesar la operación. Intentá nuevamente.",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            request_id=req_id,
        )
