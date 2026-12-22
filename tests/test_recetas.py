from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.receta import RecetaInsumo


def test_seed_recetas_progresivas_nivel1_y_nivel2(
    client: TestClient, db_session: Session
) -> None:
    """Verifica los 9 registros semilla: empanadas en Nivel 2 con merma y tarta en Nivel 1."""
    assert db_session.scalar(select(func.count(RecetaInsumo.id))) == 9

    resp_emp_carne = client.get("/productos/1/receta")
    assert resp_emp_carne.status_code == 200
    items_carne = resp_emp_carne.json()
    assert len(items_carne) == 4
    assert all(item["nivel"] == 2 for item in items_carne)
    carne_item = next(i for i in items_carne if i["insumo_id"] == 1)
    assert Decimal(carne_item["cantidad_tanda"]) == Decimal("2.0000")
    assert Decimal(carne_item["merma_pct"]) == Decimal("15.00")
    assert carne_item["insumo_nombre"] == "Carne Picada Especial"

    resp_tarta = client.get("/productos/4/receta")
    assert resp_tarta.status_code == 200
    items_tarta = resp_tarta.json()
    assert len(items_tarta) == 2
    assert all(item["cantidad_tanda"] is None and item["nivel"] == 1 for item in items_tarta)


def test_transicion_progresiva_nivel1_a_nivel2_y_eliminacion(client: TestClient) -> None:
    """POST con cantidad_tanda=None guarda Nivel 1; PATCH evoluciona a Nivel 2; DELETE limpia."""
    # Paso 1: Vincular insumo 2 (Suprema de Pollo) a producto 3 (Empanadas de Pollo) en Nivel 1
    resp_create = client.post(
        "/productos/3/receta",
        json={"insumo_id": 2, "cantidad_tanda": None},
    )
    assert resp_create.status_code == 201
    creado = resp_create.json()
    assert creado["producto_id"] == 3
    assert creado["insumo_id"] == 2
    assert creado["cantidad_tanda"] is None
    assert Decimal(creado["merma_pct"]) == Decimal("0.00")
    assert creado["nivel"] == 1
    assert creado["insumo_nombre"] == "Suprema de Pollo"

    # Paso 2: Transición progresiva a Nivel 2 completando cantidad_tanda y merma_pct
    resp_patch = client.patch(
        "/productos/3/receta/2",
        json={"cantidad_tanda": "1.7500", "merma_pct": "12.50"},
    )
    assert resp_patch.status_code == 200
    actualizado = resp_patch.json()
    assert Decimal(actualizado["cantidad_tanda"]) == Decimal("1.7500")
    assert Decimal(actualizado["merma_pct"]) == Decimal("12.50")
    assert actualizado["nivel"] == 2

    # Paso 3: Eliminar insumo de la receta
    resp_del = client.delete("/productos/3/receta/2")
    assert resp_del.status_code == 204
    assert client.get("/productos/3/receta").json() == []
    resp_del_again = client.delete("/productos/3/receta/2")
    assert resp_del_again.status_code == 404
    assert resp_del_again.json()["error"]["codigo"] == "MD-CORE-004"


def test_insumo_duplicado_retorna_409_md_prod_005(client: TestClient) -> None:
    """Intentar agregar un insumo ya vinculado al producto responde 409 MD-PROD-005."""
    response = client.post(
        "/productos/1/receta",
        json={"insumo_id": 1, "cantidad_tanda": "1.0000", "merma_pct": "5.00"},
    )
    assert response.status_code == 409
    body = response.json()
    assert body["error"]["codigo"] == "MD-PROD-005"
    assert (
        body["error"]["mensaje"]
        == "El insumo ya forma parte de la receta de este producto."
    )


def test_merma_invalida_retorna_422_md_prod_006(client: TestClient) -> None:
    """merma_pct < 0 o >= 100 (o null explícito en PATCH) responde 422 MD-PROD-006."""
    for merma_invalida in ("-0.01", "100.00", "150.00"):
        resp_post = client.post(
            "/productos/3/receta",
            json={"insumo_id": 2, "cantidad_tanda": "1.0000", "merma_pct": merma_invalida},
        )
        assert resp_post.status_code == 422
        assert resp_post.json()["error"]["codigo"] == "MD-PROD-006"
        assert (
            resp_post.json()["error"]["mensaje"]
            == "La merma debe ser un porcentaje entre 0% y menor a 100%."
        )

    resp_patch_100 = client.patch("/productos/4/receta/4", json={"merma_pct": "100"})
    assert resp_patch_100.status_code == 422
    assert resp_patch_100.json()["error"]["codigo"] == "MD-PROD-006"

    resp_patch_null = client.patch("/productos/4/receta/4", json={"merma_pct": None})
    assert resp_patch_null.status_code == 422
    assert resp_patch_null.json()["error"]["codigo"] == "MD-PROD-006"

    resp_cantidad_cero = client.patch(
        "/productos/4/receta/4", json={"cantidad_tanda": "0"}
    )
    assert resp_cantidad_cero.status_code == 422
    assert resp_cantidad_cero.json()["error"]["codigo"] == "MD-CORE-001"


def test_producto_o_insumo_inexistente_o_desactivado_retorna_404_md_core_004(
    client: TestClient,
) -> None:
    """Producto inactivo (id=8), producto inexistente o insumo inexistente devuelven 404 MD-CORE-004."""
    assert client.get("/productos/8/receta").status_code == 404
    assert client.get("/productos/8/receta").json()["error"]["codigo"] == "MD-CORE-004"

    resp_insumo_inexistente = client.post(
        "/productos/3/receta", json={"insumo_id": 999999}
    )
    assert resp_insumo_inexistente.status_code == 404
    assert resp_insumo_inexistente.json()["error"]["codigo"] == "MD-CORE-004"

    resp_patch_inexistente = client.patch(
        "/productos/3/receta/999999", json={"cantidad_tanda": "1.0"}
    )
    assert resp_patch_inexistente.status_code == 404
    assert resp_patch_inexistente.json()["error"]["codigo"] == "MD-CORE-004"
