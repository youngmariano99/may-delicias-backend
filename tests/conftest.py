from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import engine, get_db
from app.main import app


@pytest.fixture(scope="function")
def db_session() -> Generator[Session, None, None]:
    """Abre una transacción real en PostgreSQL con SAVEPOINT y la revierte al terminar el test."""
    connection = engine.connect()
    transaction = connection.begin()

    # join_transaction_mode="create_savepoint" permite que los Services ejecuten
    # db.commit() y db.rollback() sobre savepoints sin persistir cambios definitivos.
    session = Session(bind=connection, join_transaction_mode="create_savepoint")

    try:
        yield session
    finally:
        session.close()
        if transaction.is_active:
            transaction.rollback()
        connection.close()


@pytest.fixture(scope="function")
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Entrega un TestClient de FastAPI conectado a la sesión transaccional aislada."""

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
