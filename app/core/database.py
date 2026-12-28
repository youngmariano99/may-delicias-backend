import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import get_settings

settings = get_settings()

# Normalizar URL para asegurar el dialecto psycopg2 si viene como 'postgresql://'
db_url = settings.DATABASE_URL
if db_url.startswith("postgresql://"):
    db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)

# En Vercel (serverless) usar NullPool para evitar saturar conexiones contra Supabase Pooler
if os.environ.get("VERCEL") == "1":
    engine = create_engine(
        db_url,
        poolclass=NullPool,
        echo=settings.DEBUG,
    )
else:
    engine = create_engine(
        db_url,
        pool_pre_ping=True,
        echo=settings.DEBUG,
    )

# Fábrica de sesiones
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Clase base declarativa oficial para modelos SQLAlchemy 2.0."""

    pass


def get_db() -> Generator[Session]:
    """Dependencia de FastAPI para inyección de sesión de BD con cierre garantizado."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
