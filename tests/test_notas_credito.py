from decimal import Decimal

from fastapi.testclient import TestClient

from app.repositories.nota_credito_repository import NotaCreditoRepository


def test_seed_notas_credito_y_arquitectura_append_only(client: TestClient) -> None:
    """Verifica 2 notas semilla y que repositorio y router son estrictamente Append-Only."""
    resp = client.get("/notas-credito")
    assert resp.status_code == 200
    notas = resp.json()
    assert len(notas) == 2

    por_venta = {n["venta_id"]: Decimal(n["monto"]) for n in notas}
    assert por_venta[10] == Decimal("3500.00")
    assert por_venta[30] == Decimal("18000.00")

    # Verificación técnica: NotaCreditoRepository sin métodos de actualización ni borrado
    metodos_repo = [m for m in dir(NotaCreditoRepository) if not m.startswith("_")]
    for prohibido in ("delete", "eliminar", "soft_delete", "update", "actualizar"):
        assert not any(
            prohibido in metodo.lower() for metodo in metodos_repo
        ), f"Método prohibido en modelo Append-Only: {prohibido}"

    assert client.delete("/notas-credito/1").status_code == 405
    assert client.patch("/notas-credito/1", json={"monto": "100.00"}).status_code == 405
    assert client.put("/notas-credito/1", json={"monto": "100.00"}).status_code == 405


def test_emitir_nota_credito_parcial_total_y_rechazo_exceso_md_vent_006(
    client: TestClient,
) -> None:
    """Venta $10.000 -> NC $3.500 (201) -> NC $7.000 (400 MD-VENT-006) -> NC $6.500 (201 total)."""
    # Creamos producto de $10.000 y venta exacta de $10.000
    prod = client.post(
        "/productos",
        json={
            "sku": "TEST-NC-10K",
            "nombre": "Combo Test Nota Crédito",
            "categoria_id": 1,
            "precio_venta": "10000.00",
            "costo_unitario_manual": "4500.00",
            "controla_stock": False,
        },
    ).json()

    venta = client.post(
        "/ventas",
        json={
            "clave_idempotencia": "TEST-IDEMP-NC-10K",
            "cliente_ocasional_nombre": "Cliente Nota Crédito",
            "items": [{"producto_id": prod["id"], "cantidad": "1.0000"}],
        },
    )
    assert venta.status_code == 201
    venta_id = venta.json()["id"]
    assert Decimal(venta.json()["total"]) == Decimal("10000.00")

    # 1. Anulación parcial por $3.500 -> 201 Created sin alterar la venta original
    nc_parcial = client.post(
        "/notas-credito",
        json={
            "venta_id": venta_id,
            "monto": "3500.00",
            "motivo": "Devolución parcial por faltante",
        },
    )
    assert nc_parcial.status_code == 201
    assert Decimal(nc_parcial.json()["monto"]) == Decimal("3500.00")

    venta_despues = client.get(f"/ventas/{venta_id}").json()
    assert Decimal(venta_despues["total"]) == Decimal("10000.00")
    assert venta_despues["clave_idempotencia"] == "TEST-IDEMP-NC-10K"

    # 2. Intento de emitir $7.000 adicionales (3500 + 7000 > 10000) -> 400 MD-VENT-006
    nc_exceso = client.post(
        "/notas-credito",
        json={
            "venta_id": venta_id,
            "monto": "7000.00",
            "motivo": "Exceso de saldo disponible",
        },
    )
    assert nc_exceso.status_code == 400
    assert nc_exceso.json()["error"]["codigo"] == "MD-VENT-006"
    assert (
        nc_exceso.json()["error"]["mensaje"]
        == "El monto de la nota de crédito supera el saldo disponible de la venta."
    )

    # 3. Completar anulación total exacta por el saldo restante ($6.500) -> 201
    nc_saldo = client.post(
        "/notas-credito",
        json={
            "venta_id": venta_id,
            "monto": "6500.00",
            "motivo": "Anulación del saldo remanente",
        },
    )
    assert nc_saldo.status_code == 201

    # 4. Cualquier monto adicional ($0.01) vuelve a fallar con 400 MD-VENT-006
    nc_extra = client.post(
        "/notas-credito",
        json={
            "venta_id": venta_id,
            "monto": "0.01",
            "motivo": "Intento sobre venta ya anulada al 100%",
        },
    )
    assert nc_extra.status_code == 400
    assert nc_extra.json()["error"]["codigo"] == "MD-VENT-006"

    # 5. Listado filtrado por venta_id suma exactamente $10.000
    notas_venta = client.get(f"/notas-credito?venta_id={venta_id}").json()
    assert len(notas_venta) == 2
    assert sum((Decimal(n["monto"]) for n in notas_venta), Decimal("0.00")) == Decimal(
        "10000.00"
    )
    assert client.get(f"/notas-credito/{nc_parcial.json()['id']}").status_code == 200


def test_nota_credito_venta_inexistente_y_validaciones(client: TestClient) -> None:
    """Venta/nota inexistente devuelve 404 MD-CORE-004; monto <= 0 o motivo vacío 422."""
    resp_404 = client.post(
        "/notas-credito",
        json={"venta_id": 999999, "monto": "100.00", "motivo": "Venta inexistente"},
    )
    assert resp_404.status_code == 404
    assert resp_404.json()["error"]["codigo"] == "MD-CORE-004"

    assert client.get("/notas-credito/999999").status_code == 404

    assert (
        client.post(
            "/notas-credito",
            json={"venta_id": 1, "monto": "0.00", "motivo": "Monto cero"},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/notas-credito",
            json={"venta_id": 1, "monto": "100.00", "motivo": "   "},
        ).status_code
        == 422
    )
