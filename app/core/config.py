from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración global de la aplicación cargada desde variables de entorno."""

    APP_NAME: str = "May Delicias API"
    APP_ENV: str = "development"
    DEBUG: bool = False
    DATABASE_URL: str = "postgresql+psycopg2://usuario:clave@localhost:5432/may_delicias"
    CORS_ORIGINS: str = "http://localhost:3000"
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/app.log"
    LOG_MAX_BYTES: int = 5 * 1024 * 1024
    LOG_BACKUP_COUNT: int = 5

    # Seguridad / Autenticación con Supabase Auth (JWT)
    AUTH_ENABLED: bool = False
    SUPABASE_URL: str = ""
    SUPABASE_JWT_SECRET: str = ""
    ALLOWED_EMAILS: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Devuelve la lista saneada de orígenes permitidos para CORS."""
        return [
            origin.strip()
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]

    @property
    def allowed_emails_set(self) -> frozenset[str]:
        """Lista opcional de correos autorizados a operar la API (en minúsculas)."""
        return frozenset(
            email.strip().lower()
            for email in self.ALLOWED_EMAILS.split(",")
            if email.strip()
        )


@lru_cache
def get_settings() -> Settings:
    """Retorna una instancia única cacheada de Settings."""
    return Settings()
