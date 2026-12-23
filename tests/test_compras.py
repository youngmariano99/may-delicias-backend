from datetime import date, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.compra import Compra
from app.repositories.compra_repository import CompraRepository


def test_listar_compras_seed_filtros_fecha_proveedor_y_append_only(
    client: TestClient,
) -> None:
    """Verifica 8 compras semilla ordenadas por fecha DESC, filtros y modelo Append-Only."""
    resp = client.get("/compras")
    assert resp.status_code == 200
    compras = resp.json()
    assert len(compras) == 8

    fechas = [date.fromisoformat(c["fecha"]) for c in compras]
    assert fechas == sorted(fechas, reverse=True)

    # Filtro por proveedor_id=1 (Carnicería El Gaucho: 3 compras en seed)
    prov1 = client.get("/compras?proveedor_id=1").json()
    assert len(prov1) == 3
    assert all(c["proveedor_id"] == 1 for c in prov1)
    assert all(c["proveedor_nombre"] == "Carnicería El Gaucho" for c in prov1)

    # Filtro por rango de fechas (ventana de 10 días hasta la compra más reciente)
    fecha_max = fechas[0]
    fecha_min_ventana = fecha_max - timedelta(days=10)
    recientes = client.get(
        f"/compras?fecha_desde={fecha_min_ventana.isoformat()}&fecha_hasta={fecha_max.isoformat()}"
    ).json()
    assert 1 <= len(recientes) < 8
    assert all(
        fecha_min_ventana <= date.fromisoformat(c["fecha"]) <= fecha_max
        for c in recientes
    )

    # Verificación Append-Only
    metodos_repo = [m for m in dir(CompraRepository) if not m.startswith("_")]
    for prohibido in ("delete", "eliminar", "soft_delete"):
        assert not any(prohibido in metodo.lower() for metodo in metodos_repo)

    assert client.delete("/compras/1").status_code == 405
    assert client.patch("/compras/1", json={"monto_total": "100.00"}).status_code == 405
    assert client.put("/compras/1", json={"monto_total": "100.00"}).status_code == 405


def test_registrar_compra_simple_sin_precios_vinculados(client: TestClient) -> None:
    """POST /compras simple sin proveedor ni actualización de precios responde HTTP 201."""
    payload = {
        "descripcion": "  Bolsas y bandejas descartables  ",
        "monto_total": "25400.50",
        "medio_pago": "MERCADO_PAGO",
    }
    resp = client.post("/compras", json=payload)
    assert resp.status_code == 201
    creada = resp.json()

    assert creada["descripcion"] == "Bolsas y bandejas descartables"
    assert Decimal(creada["monto_total"]) == Decimal("25400.50")
    assert creada["medio_pago"] == "MERCADO_PAGO"
    assert creada["proveedor_id"] is None
    assert creada["precios_actualizados"] == 0

    consulta = client.get(f"/compras/{creada['id']}")
    assert consulta.status_code == 200
    assert consulta.json()["descripcion"] == "Bolsas y bandejas descartables"


def test_registrar_compra_con_actualizacion_precios_vinculada_en_acid(
    client: TestClient,
) -> None:
    """POST /compras con actualizaciones_precios actualiza insumos e inserta historial con compra_id."""
    payload = {
        "proveedor_id": 1,
        "descripcion": "Compra de carne picada con aumento de lista",
        "monto_total": "58000.00",
        "medio_pago": "TRANSFERENCIA",
        "actualizaciones_precios": [
            {"insumo_id": 1, "precio_unitario": "10800.00"},
        ],
    }
    resp = client.post("/compras", json=payload)
    assert resp.status_code == 201
    creada = resp.json()
    compra_id = creada["id"]

    assert creada["proveedor_id"] == 1
    assert creada["proveedor_nombre"] == "Carnicería El Gaucho"
    assert creada["precios_actualizados"] == 1

    # Insumo 1 refleja inmediatamente el nuevo costo de reposición
    insumo = client.get("/insumos/1").json()
    assert Decimal(insumo["costo_reposicion"]) == Decimal("10800.00")

    # Historial de precios contiene el registro más reciente vinculado por compra_id
    historial = client.get("/insumos/1/historial-precios").json()
    ultimo = historial[0]
    assert ultimo["compra_id"] == compra_id
    assert ultimo["proveedor_id"] == 1
    assert Decimal(ultimo["precio_unitario"]) == Decimal("10800.00")
    assert ultimo["compra_descripcion"] == "Compra de carne picada con aumento de lista"


def test_compra_validaciones_errores_y_rollback_acid(
    client: TestClient, db_session: Session
) -> None:
    """Valida MD-CLIC-002, MD-CLIC-003, MD-INSU-002, MD-INSU-003 y rollback ante insumo inexistente."""
    for monto_invalido in ("0.00", "-100.00"):
        resp_monto = client.post(
            "/compras",
            json={
                "descripcion": "Gasto inválido",
                "monto_total": monto_invalido,
                "medio_pago": "EFECTIVO",
            },
        )
        assert resp_monto.status_code == 422
        assert resp_monto.json()["error"]["codigo"] == "MD-CLIC-002"
        assert (
            resp_monto.json()["error"]["mensaje"]
            == "El monto de la compra debe ser mayor a cero."
        )

    resp_medio = client.post(
        "/compras",
        json={
            "descripcion": "Medio inválido",
            "monto_total": "1000.00",
            "medio_pago": "CHEQUE",
        },
    )
    assert resp_medio.status_code == 422
    assert resp_medio.json()["error"]["codigo"] == "MD-CLIC-003"

    resp_precio_neg = client.post(
        "/compras",
        json={
            "descripcion": "Precio insumo negativo",
            "monto_total": "1000.00",
            "medio_pago": "EFECTIVO",
            "actualizaciones_precios": [{"insumo_id": 1, "precio_unitario": "-5.00"}],
        },
    )
    assert resp_precio_neg.status_code == 422
    assert resp_precio_neg.json()["error"]["codigo"] == "MD-INSU-003"

    # Proveedor desactivado (id=4) -> 404 MD-INSU-002
    resp_prov = client.post(
        "/compras",
        json={
            "proveedor_id": 4,
            "descripcion": "Compra a proveedor inactivo",
            "monto_total": "5000.00",
            "medio_pago": "CUENTA_DNI",
        },
    )
    assert resp_prov.status_code == 404
    assert resp_prov.json()["error"]["codigo"] == "MD-INSU-002"

    # Insumo inexistente dentro de actualizaciones_precios -> 404 MD-CORE-004 + rollback ACID
    compras_antes = db_session.scalar(select(func.count(Compra.id)))
    resp_insumo_404 = client.post(
        "/compras",
        json={
            "proveedor_id": 1,
            "descripcion": "Compra con insumo inexistente",
            "monto_total": "15000.00",
            "medio_pago": "EFECTIVO",
            "actualizaciones_precios": [
                {"insumo_id": 999999, "precio_unitario": "2000.00"}
            ],
        },
    )
    assert resp_insumo_404.status_code == 404
    assert resp_insumo_404.json()["error"]["codigo"] == "MD-CORE-004"
    db_session.expire_all()
    assert db_session.scalar(select(func.count(Compra.id))) == compras_antes

    assert client.get("/compras/999999").status_code == 404
