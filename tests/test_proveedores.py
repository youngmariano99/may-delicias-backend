from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session


def test_listar_proveedores_activos(client: TestClient) -> None:
    """GET /proveedores devuelve 200 OK únicamente con proveedores activos (sin soft-deleted)."""
    response = client.get("/proveedores")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 3
    assert all(p["eliminado_en"] is None for p in data)
    nombres = [p["nombre"] for p in data]
    assert "Proveedor Inactivo SRL" not in nombres


def test_crear_y_obtener_proveedor(client: TestClient) -> None:
    """POST /proveedores crea con HTTP 201 y GET /proveedores/{id} lo devuelve con HTTP 200."""
    payload = {
        "nombre": "Molino del Sur SA",
        "contacto": "+54 9 2923 512345",
        "rubro": "Harinas y Panadería",
        "notas": "Entrega miércoles por la tarde",
    }

    creado_resp = client.post("/proveedores", json=payload)
    assert creado_resp.status_code == 201
    creado = creado_resp.json()
    assert creado["id"] > 0
    assert creado["nombre"] == payload["nombre"]
    assert creado["contacto"] == payload["contacto"]
    assert creado["rubro"] == payload["rubro"]
    assert creado["notas"] == payload["notas"]
    assert creado["eliminado_en"] is None

    get_resp = client.get(f"/proveedores/{creado['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["nombre"] == payload["nombre"]


def test_actualizar_proveedor_parcial(client: TestClient) -> None:
    """PATCH /proveedores/{id} actualiza solo los campos enviados y rechaza nombre nulo (422)."""
    creado = client.post(
        "/proveedores",
        json={"nombre": "Lácteos La Pradera", "rubro": "Lácteos"},
    ).json()
    prov_id = creado["id"]

    patch_resp = client.patch(
        f"/proveedores/{prov_id}",
        json={"contacto": "+54 9 2923 599999", "notas": "Muzzarella en barra"},
    )
    assert patch_resp.status_code == 200
    actualizado = patch_resp.json()
    assert actualizado["nombre"] == "Lácteos La Pradera"
    assert actualizado["rubro"] == "Lácteos"
    assert actualizado["contacto"] == "+54 9 2923 599999"
    assert actualizado["notas"] == "Muzzarella en barra"

    invalido_resp = client.patch(f"/proveedores/{prov_id}", json={"nombre": None})
    assert invalido_resp.status_code == 422
    assert invalido_resp.json()["error"]["codigo"] == "MD-CORE-001"


def test_soft_delete_oculta_proveedor(client: TestClient, db_session: Session) -> None:
    """DELETE /proveedores/{id} retorna 204, setea eliminado_en y lo oculta de GET."""
    creado = client.post(
        "/proveedores",
        json={"nombre": "Descartables Express", "rubro": "Envases"},
    ).json()
    prov_id = creado["id"]

    del_resp = client.delete(f"/proveedores/{prov_id}")
    assert del_resp.status_code == 204

    # Verificar que sigue existiendo en BD con eliminado_en IS NOT NULL (no borrado físico)
    eliminado_en = db_session.execute(
        text("SELECT eliminado_en FROM proveedores WHERE id = :id"),
        {"id": prov_id},
    ).scalar_one()
    assert eliminado_en is not None

    # Deja de aparecer en el listado activo
    ids_activos = [p["id"] for p in client.get("/proveedores").json()]
    assert prov_id not in ids_activos

    # GET y PATCH posteriores devuelven 404 con código MD-CORE-004
    for resp in (
        client.get(f"/proveedores/{prov_id}"),
        client.patch(f"/proveedores/{prov_id}", json={"rubro": "Otro"}),
        client.delete(f"/proveedores/{prov_id}"),
    ):
        assert resp.status_code == 404
        assert resp.json()["error"]["codigo"] == "MD-CORE-004"


def test_proveedor_inexistente_o_desactivado_retorna_404_md_core_004(
    client: TestClient,
) -> None:
    """GET y PATCH sobre ID inexistente o proveedor soft-deleted (id=4 del seed) devuelven 404 MD-CORE-004."""
    for target_id in (999999, 4):
        get_resp = client.get(f"/proveedores/{target_id}")
        assert get_resp.status_code == 404
        assert get_resp.json()["error"]["codigo"] == "MD-CORE-004"
        assert (
            get_resp.json()["error"]["mensaje"]
            == "El registro solicitado no existe o fue desactivado."
        )

        patch_resp = client.patch(
            f"/proveedores/{target_id}", json={"notas": "Intento edición"}
        )
        assert patch_resp.status_code == 404
        assert patch_resp.json()["error"]["codigo"] == "MD-CORE-004"
