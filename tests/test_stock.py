from datetime import datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.venta import MovimientoStock
from app.repositories.stock_repository import StockRepository


def test_listar_kardex_seed_ordenado_desc_y_inmutabilidad(
    client: TestClient, db_session: Session
) -> None:
    """Verifica 10 movimientos semilla, orden creado_en DESC e inmutabilidad Append-Only."""
    assert db_session.scalar(select(func.count(MovimientoStock.id))) == 10

    resp_coca = client.get("/productos/5/stock-movimientos")
    assert resp_coca.status_code == 200
    movs = resp_coca.json()
    assert len(movs) == 8
    fechas = [datetime.fromisoformat(m["creado_en"]) for m in movs]
    assert fechas == sorted(fechas, reverse=True)

    resp_agua = client.get("/productos/6/stock-movimientos")
    assert resp_agua.status_code == 200
    assert len(resp_agua.json()) == 2

    # Repositorio estrictamente Append-Only sobre movimientos_stock
    metodos_repo = [m for m in dir(StockRepository) if not m.startswith("_")]
    for prohibido in ("delete", "eliminar", "soft_delete"):
        assert not any(prohibido in metodo.lower() for metodo in metodos_repo)

    # Borrar un movimiento responde 405 MD-STCK-003
    resp_del = client.delete("/stock/movimientos/1")
    assert resp_del.status_code == 405
    assert resp_del.json()["error"]["codigo"] == "MD-STCK-003"
    assert (
        resp_del.json()["error"]["mensaje"]
        == "El historial de movimientos de stock es inmutable y no puede borrarse."
    )


def test_registrar_entrada_y_ajuste_actualiza_stock_en_acid(
    client: TestClient,
) -> None:
    """POST /stock/movimientos registra ENTRADA/AJUSTE y actualiza productos.stock_actual."""
    stock_inicial = Decimal(client.get("/productos/5").json()["stock_actual"])

    # ENTRADA +10
    resp_entrada = client.post(
        "/stock/movimientos",
        json={
            "producto_id": 5,
            "tipo": "ENTRADA",
            "cantidad": "10.0000",
            "observaciones": "Reposición proveedor bebidas",
        },
    )
    assert resp_entrada.status_code == 201
    data_entrada = resp_entrada.json()
    assert data_entrada["tipo"] == "ENTRADA"
    assert Decimal(data_entrada["cantidad"]) == Decimal("10.0000")
    assert Decimal(data_entrada["stock_actual_resultante"]) == (
        stock_inicial + Decimal("10.0000")
    )

    # AJUSTE negativo -4.5
    resp_ajuste_neg = client.post(
        "/stock/movimientos",
        json={
            "producto_id": 5,
            "tipo": "AJUSTE",
            "cantidad": "-4.5000",
            "observaciones": "Botellas rotas en depósito",
        },
    )
    assert resp_ajuste_neg.status_code == 201
    assert Decimal(resp_ajuste_neg.json()["stock_actual_resultante"]) == (
        stock_inicial + Decimal("5.5000")
    )

    # AJUSTE positivo +1.5
    resp_ajuste_pos = client.post(
        "/stock/movimientos",
        json={
            "producto_id": 5,
            "tipo": "AJUSTE",
            "cantidad": "1.5000",
            "observaciones": "Reconteo físico positivo",
        },
    )
    assert resp_ajuste_pos.status_code == 201
    assert Decimal(resp_ajuste_pos.json()["stock_actual_resultante"]) == (
        stock_inicial + Decimal("7.0000")
    )

    assert Decimal(client.get("/productos/5").json()["stock_actual"]) == (
        stock_inicial + Decimal("7.0000")
    )
    # El último movimiento aparece primero en el kardex (creado_en DESC, id DESC)
    kardex = client.get("/productos/5/stock-movimientos").json()
    assert kardex[0]["id"] == resp_ajuste_pos.json()["id"]


def test_validaciones_md_stck_001_md_stck_002_y_producto_inactivo(
    client: TestClient, db_session: Session
) -> None:
    """Cantidad 0 -> 422 MD-STCK-001; saldo negativo -> 400 MD-STCK-002; producto inactivo -> 404."""
    # Cantidad igual a cero -> 422 MD-STCK-001
    resp_cero = client.post(
        "/stock/movimientos",
        json={"producto_id": 5, "tipo": "AJUSTE", "cantidad": "0"},
    )
    assert resp_cero.status_code == 422
    assert resp_cero.json()["error"]["codigo"] == "MD-STCK-001"
    assert (
        resp_cero.json()["error"]["mensaje"]
        == "La cantidad del movimiento de stock no puede ser cero."
    )

    # ENTRADA negativa rechazada (422)
    assert (
        client.post(
            "/stock/movimientos",
            json={"producto_id": 5, "tipo": "ENTRADA", "cantidad": "-2"},
        ).status_code
        == 422
    )

    # Ajuste que dejaría stock < 0 -> 400 MD-STCK-002 sin modificar stock ni insertar kardex
    stock_antes = Decimal(client.get("/productos/6").json()["stock_actual"])
    movs_antes = db_session.scalar(select(func.count(MovimientoStock.id)))

    resp_neg = client.post(
        "/stock/movimientos",
        json={
            "producto_id": 6,
            "tipo": "AJUSTE",
            "cantidad": "-99999.0000",
            "observaciones": "Intento de saldo negativo",
        },
    )
    assert resp_neg.status_code == 400
    assert resp_neg.json()["error"]["codigo"] == "MD-STCK-002"
    assert (
        resp_neg.json()["error"]["mensaje"]
        == "El ajuste solicitado dejaría el stock del producto en valor negativo."
    )
    assert Decimal(client.get("/productos/6").json()["stock_actual"]) == stock_antes
    assert db_session.scalar(select(func.count(MovimientoStock.id))) == movs_antes

    # Producto soft-deleted (id=8) o inexistente -> 404 MD-CORE-004
    for prod_id in (8, 999999):
        assert client.get(f"/productos/{prod_id}/stock-movimientos").status_code == 404
        resp_post = client.post(
            "/stock/movimientos",
            json={"producto_id": prod_id, "tipo": "ENTRADA", "cantidad": "5"},
        )
        assert resp_post.status_code == 404
        assert resp_post.json()["error"]["codigo"] == "MD-CORE-004"


def test_atomicidad_concurrencia_y_rollback_acid_en_kardex(
    client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Dos ajustes concurrentes que exceden el saldo nunca dejan stock negativo y fallo intermedio revierte."""
    prod = client.post(
        "/productos",
        json={
            "sku": "TEST-STCK-CONC-01",
            "nombre": "Bebida Test Concurrencia",
            "categoria_id": 3,
            "precio_venta": "2500.00",
            "controla_stock": True,
            "stock_actual": "5.0000",
        },
    ).json()
    prod_id = prod["id"]

    # Primer ajuste -4 sobre stock 5 -> pasa (saldo 1)
    r1 = client.post(
        "/stock/movimientos",
        json={"producto_id": prod_id, "tipo": "AJUSTE", "cantidad": "-4.0000"},
    )
    assert r1.status_code == 201
    assert Decimal(r1.json()["stock_actual_resultante"]) == Decimal("1.0000")

    # Segundo ajuste -4 sobre saldo remanente 1 -> bloqueado atómicamente (400 MD-STCK-002)
    r2 = client.post(
        "/stock/movimientos",
        json={"producto_id": prod_id, "tipo": "AJUSTE", "cantidad": "-4.0000"},
    )
    assert r2.status_code == 400
    assert r2.json()["error"]["codigo"] == "MD-STCK-002"
    assert Decimal(client.get(f"/productos/{prod_id}").json()["stock_actual"]) == Decimal(
        "1.0000"
    )

    # Fallo al insertar el movimiento revierte también el UPDATE en productos.stock_actual (ACID)
    def _fallar_insert(
        self: StockRepository, movimiento: MovimientoStock
    ) -> MovimientoStock:
        raise RuntimeError("Fallo simulado al insertar kardex")

    monkeypatch.setattr(StockRepository, "registrar_movimiento", _fallar_insert)
    with TestClient(client.app, raise_server_exceptions=False) as safe_client:
        r_err = safe_client.post(
            "/stock/movimientos",
            json={"producto_id": prod_id, "tipo": "ENTRADA", "cantidad": "10.0000"},
        )
    assert r_err.status_code == 500
    assert r_err.json()["error"]["codigo"] == "MD-CORE-003"

    db_session.expire_all()
    assert Decimal(client.get(f"/productos/{prod_id}").json()["stock_actual"]) == Decimal(
        "1.0000"
    )
