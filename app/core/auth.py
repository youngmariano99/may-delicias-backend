from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import jwt
from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import logger

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class UsuarioAutenticado:
    """Identidad verificada criptográficamente desde el JWT de Supabase Auth."""

    sub: str
    email: str | None


@lru_cache(maxsize=4)
def _obtener_jwk_client(jwks_url: str) -> jwt.PyJWKClient:
    """Cachea el cliente JWKS de Supabase Auth (ES256/RS256) con TTL de claves."""
    return jwt.PyJWKClient(jwks_url, cache_keys=True, lifespan=3600)


def _decodificar_token_supabase(token: str) -> dict[str, Any]:
    """Verifica firma, expiración, audiencia e issuer del JWT emitido por Supabase Auth."""
    settings = get_settings()
    supabase_url = settings.SUPABASE_URL.rstrip("/")
    issuer = f"{supabase_url}/auth/v1" if supabase_url else None

    try:
        header = jwt.get_unverified_header(token)
        alg = str(header.get("alg", ""))
    except jwt.PyJWTError as exc:
        raise AppError(
            codigo="MD-AUTH-002",
            mensaje="Tu sesión expiró. Volvé a iniciar sesión para continuar.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc

    try:
        if alg == "HS256" and settings.SUPABASE_JWT_SECRET:
            payload = jwt.decode(
                token,
                settings.SUPABASE_JWT_SECRET,
                algorithms=["HS256"],
                audience="authenticated",
                issuer=issuer,
                options={"verify_iss": bool(issuer)},
            )
            return dict(payload)

        if alg in {"ES256", "RS256"} and supabase_url:
            jwks_url = f"{supabase_url}/auth/v1/.well-known/jwks.json"
            signing_key = _obtener_jwk_client(jwks_url).get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["ES256", "RS256"],
                audience="authenticated",
                issuer=issuer,
            )
            return dict(payload)
    except jwt.PyJWTError as exc:
        logger.warning("JWT de Supabase rechazado (%s)", type(exc).__name__)
    except Exception as exc:
        logger.error("Error consultando JWKS de Supabase (%s)", type(exc).__name__)

    raise AppError(
        codigo="MD-AUTH-002",
        mensaje="Tu sesión expiró. Volvé a iniciar sesión para continuar.",
        status_code=status.HTTP_401_UNAUTHORIZED,
    )


def requerir_autenticacion(
    credenciales: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> UsuarioAutenticado:
    """Dependencia FastAPI que blinda todos los endpoints de negocio mediante JWT de Supabase."""
    settings = get_settings()
    if not settings.AUTH_ENABLED:
        return UsuarioAutenticado(sub="local-dev", email=None)

    if credenciales is None or credenciales.scheme.lower() != "bearer" or not credenciales.credentials:
        raise AppError(
            codigo="MD-AUTH-002",
            mensaje="Tu sesión expiró. Volvé a iniciar sesión para continuar.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    payload = _decodificar_token_supabase(credenciales.credentials)
    sub = str(payload.get("sub", "")).strip()
    email_raw = payload.get("email")
    email = str(email_raw).strip().lower() if isinstance(email_raw, str) and email_raw.strip() else None

    if not sub:
        raise AppError(
            codigo="MD-AUTH-002",
            mensaje="Tu sesión expiró. Volvé a iniciar sesión para continuar.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    allowed = settings.allowed_emails_set
    if allowed and (email is None or email not in allowed):
        logger.warning("Acceso denegado (MD-AUTH-003) para correo no autorizado")
        raise AppError(
            codigo="MD-AUTH-003",
            mensaje="No tenés permisos suficientes para realizar esta acción.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    return UsuarioAutenticado(sub=sub, email=email)
