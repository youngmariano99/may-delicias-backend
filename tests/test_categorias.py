from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session


def test_listar_categorias_activas(client: TestClient) -> None:
    """GET /categorias devuelve 200 OK únicamente con las categorías activas (sin soft-deleted)."""
    response = client.get("/categorias")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 3
    assert all(c["eliminado_en"] is None for c in data)
    nombres = [c["nombre"] for c in data]
    assert "Empanadas" in nombres
    assert "Tartas" in nombres
    assert "Bebidas" in nombres
    assert "Rotisería Discontinuada" not in nombres


def test_crear_categoria_y_conflicto_nombre_md_prod_003(client: TestClient) -> None:
    """POST /categorias crea con 201 y un nombre duplicado responde 409 Conflict (MD-PROD-003)."""
    resp_ok = client.post("/categorias", json={"nombre": "Pizzas Artesanales"})
    assert resp_ok.status_code == 201
    creada = resp_ok.json()
    assert creada["id"] > 0
    assert creada["nombre"] == "Pizzas Artesanales"
    assert creada["eliminado_en"] is None

    # Duplicado exacto y duplicado en distinto case -> 409 MD-PROD-003
    for duplicado in ("Pizzas Artesanales", "pizzas artesanales", "Empanadas"):
        resp_dup = client.post("/categorias", json={"nombre": duplicado})
        assert resp_dup.status_code == 409
        assert resp_dup.json()["error"]["codigo"] == "MD-PROD-003"
        assert resp_dup.json()["error"]["mensaje"] == "Ya existe una categoría con ese nombre."


def test_actualizar_categoria_y_errores(client: TestClient) -> None:
    """PATCH /categorias/{id} edita el nombre, rechaza duplicados (MD-PROD-003) y 404 (MD-CORE-004)."""
    creada = client.post("/categorias", json={"nombre": "Postres Caseros"}).json()
    cat_id = creada["id"]

    patch_ok = client.patch(f"/categorias/{cat_id}", json={"nombre": "Postres y Dulces"})
    assert patch_ok.status_code == 200
    assert patch_ok.json()["nombre"] == "Postres y Dulces"

    patch_dup = client.patch(f"/categorias/{cat_id}", json={"nombre": "Empanadas"})
    assert patch_dup.status_code == 409
    assert patch_dup.json()["error"]["codigo"] == "MD-PROD-003"

    patch_null = client.patch(f"/categorias/{cat_id}", json={"nombre": None})
    assert patch_null.status_code == 422
    assert patch_null.json()["error"]["codigo"] == "MD-CORE-001"

    # ID inexistente y categoría soft-deleted del seed (id=4)
    for target_id in (999999, 4):
        assert client.get(f"/categorias/{target_id}").status_code == 404
        resp_nf = client.patch(f"/categorias/{target_id}", json={"nombre": "Otra"})
        assert resp_nf.status_code == 404
        assert resp_nf.json()["error"]["codigo"] == "MD-CORE-004"


def test_delete_categoria_con_productos_activos_rechaza_md_prod_004(
    client: TestClient,
) -> None:
    """DELETE /categorias/{id} con productos activos asociados responde 409 Conflict (MD-PROD-004)."""
    # Categoría 1 ('Empanadas') tiene productos activos en db/02_seed.sql
    resp = client.delete("/categorias/1")

    assert resp.status_code == 409
    assert resp.json()["error"]["codigo"] == "MD-PROD-004"
    assert (
        resp.json()["error"]["mensaje"]
        == "No se puede desactivar la categoría porque tiene productos activos asociados."
    )

    # La categoría sigue activa en GET /categorias
    ids_activos = [c["id"] for c in client.get("/categorias").json()]
    assert 1 in ids_activos


def test_delete_categoria_sin_productos_activos_aplica_soft_delete(
    client: TestClient, db_session: Session
) -> None:
    """DELETE /categorias/{id} sin productos activos aplica Soft Delete (204) y la excluye de GET."""
    creada = client.post("/categorias", json={"nombre": "Categoría Temporal"}).json()
    cat_id = creada["id"]

    del_resp = client.delete(f"/categorias/{cat_id}")
    assert del_resp.status_code == 204

    # Sigue existiendo en BD con eliminado_en IS NOT NULL (no borrado físico)
    eliminado_en = db_session.execute(
        text("SELECT eliminado_en FROM categorias WHERE id = :id"),
        {"id": cat_id},
    ).scalar_one()
    assert eliminado_en is not None

    # Excluida de GET /categorias y 404 MD-CORE-004 en consulta directa
    ids_activos = [c["id"] for c in client.get("/categorias").json()]
    assert cat_id not in ids_activos

    get_resp = client.get(f"/categorias/{cat_id}")
    assert get_resp.status_code == 404
    assert get_resp.json()["error"]["codigo"] == "MD-CORE-004"
