from datetime import UTC, datetime, timedelta

import jwt
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings

TEST_JWT_SECRET = "clave-secreta-solo-para-tests-unitarios-may-delicias-32bytes"


def _emitir_token_prueba(email: str = "duena@maydelicias.com", expirado: bool = False) -> str:
    ahora = datetime.now(UTC)
    exp = ahora - timedelta(minutes=5) if expirado else ahora + timedelta(hours=1)
    return jwt.encode(
        {
            "sub": "00000000-0000-0000-0000-000000000001",
            "aud": "authenticated",
            "email": email,
            "iss": "https://test.supabase.co/auth/v1",
            "exp": exp,
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )


def test_auth_bloquea_sin_token_y_permite_health(
    client: TestClient, monkeypatch
) -> None:
    """Con AUTH_ENABLED=True, los endpoints de negocio devuelven 401 MD-AUTH-002 y /health sigue 200."""
    test_settings = Settings(
        AUTH_ENABLED=True,
        SUPABASE_URL="https://test.supabase.co",
        SUPABASE_JWT_SECRET=TEST_JWT_SECRET,
    )
    monkeypatch.setattr("app.core.auth.get_settings", lambda: test_settings)

    res_health = client.get("/health")
    assert res_health.status_code == 200

    res_sin_token = client.get("/productos")
    assert res_sin_token.status_code == 401
    assert res_sin_token.json()["error"]["codigo"] == "MD-AUTH-002"


def test_auth_rechaza_token_expirado_y_acepta_valido(
    client: TestClient, monkeypatch
) -> None:
    """Verifica rechazo de token expirado (401 MD-AUTH-002) y acceso con JWT válido."""
    test_settings = Settings(
        AUTH_ENABLED=True,
        SUPABASE_URL="https://test.supabase.co",
        SUPABASE_JWT_SECRET=TEST_JWT_SECRET,
        ALLOWED_EMAILS="duena@maydelicias.com",
    )
    monkeypatch.setattr("app.core.auth.get_settings", lambda: test_settings)

    token_expirado = _emitir_token_prueba(expirado=True)
    res_exp = client.get("/productos", headers={"Authorization": f"Bearer {token_expirado}"})
    assert res_exp.status_code == 401
    assert res_exp.json()["error"]["codigo"] == "MD-AUTH-002"

    token_otro = _emitir_token_prueba(email="intruso@externo.com")
    res_forbidden = client.get("/productos", headers={"Authorization": f"Bearer {token_otro}"})
    assert res_forbidden.status_code == 403
    assert res_forbidden.json()["error"]["codigo"] == "MD-AUTH-003"

    token_ok = _emitir_token_prueba(email="duena@maydelicias.com")
    res_ok = client.get("/productos", headers={"Authorization": f"Bearer {token_ok}"})
    assert res_ok.status_code == 200

    # Verificar que get_settings real no se rompió
    assert get_settings().APP_NAME
