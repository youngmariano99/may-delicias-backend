from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session


def test_listar_clientes_activos_y_paginacion(
    client: TestClient, db_session: Session
) -> None:
    """Verifica 10 registros en seed (9 activos + 1 desactivado) y paginación skip/limit."""
    total_bd = db_session.execute(text("SELECT COUNT(*) FROM clientes")).scalar_one()
    assert total_bd == 10

    resp_todos = client.get("/clientes")
    assert resp_todos.status_code == 200
    activos = resp_todos.json()
    assert len(activos) == 9
    assert all(c["eliminado_en"] is None for c in activos)
    assert all(c["nombre"] != "Cliente Duplicado Viejo" for c in activos)

    # Paginación en 3 páginas: 4 + 4 + 1 = 9 sin superposición
    pag1 = client.get("/clientes?skip=0&limit=4").json()
    pag2 = client.get("/clientes?skip=4&limit=4").json()
    pag3 = client.get("/clientes?skip=8&limit=4").json()
    assert [len(pag1), len(pag2), len(pag3)] == [4, 4, 1]
    ids_paginados = [c["id"] for c in pag1 + pag2 + pag3]
    assert ids_paginados == [c["id"] for c in activos]


def test_busqueda_ilike_por_nombre_y_whatsapp_excluye_desactivados(
    client: TestClient,
) -> None:
    """GET /clientes?q= filtra por nombre o whatsapp con ILIKE parametrizado excluyendo bajas."""
    por_nombre = client.get("/clientes?q=lucía").json()
    assert len(por_nombre) == 1
    assert por_nombre[0]["nombre"] == "Lucía Fernández"

    por_whatsapp = client.get("/clientes?q=501002").json()
    assert len(por_whatsapp) == 1
    assert por_whatsapp[0]["nombre"] == "Martín Gómez"
    assert por_whatsapp[0]["whatsapp"] == "+54 9 2923 501002"

    # Cliente desactivado (id=10 'Cliente Duplicado Viejo') nunca aparece en búsqueda
    assert client.get("/clientes?q=Duplicado").json() == []

    # Comodines literales escapados (% no debe devolver todos los registros)
    assert client.get("/clientes?q=%25").json() == []

    # Término solo con espacios devuelve el listado completo de activos
    assert len(client.get("/clientes?q=   ").json()) == 9


def test_crear_obtener_y_editar_cliente(client: TestClient) -> None:
    """Valida POST /clientes (201), GET /{id} (200), PATCH /{id} (200) y validaciones 422."""
    resp_crear = client.post(
        "/clientes",
        json={
            "nombre": "  Romina Salgado  ",
            "whatsapp": " +54 9 2923 509988 ",
            "notas": "  Sarmiento 123 - Piso 2  ",
        },
    )
    assert resp_crear.status_code == 201
    creado = resp_crear.json()
    cliente_id = creado["id"]
    assert creado["nombre"] == "Romina Salgado"
    assert creado["whatsapp"] == "+54 9 2923 509988"
    assert creado["notas"] == "Sarmiento 123 - Piso 2"
    assert creado["eliminado_en"] is None

    resp_get = client.get(f"/clientes/{cliente_id}")
    assert resp_get.status_code == 200
    assert resp_get.json()["nombre"] == "Romina Salgado"

    resp_patch = client.patch(
        f"/clientes/{cliente_id}",
        json={"whatsapp": "+54 9 2923 509900", "notas": "Retira por mostrador"},
    )
    assert resp_patch.status_code == 200
    actualizado = resp_patch.json()
    assert actualizado["nombre"] == "Romina Salgado"
    assert actualizado["whatsapp"] == "+54 9 2923 509900"
    assert actualizado["notas"] == "Retira por mostrador"

    # Nombre vacío o null explícito en PATCH -> 422 MD-CORE-001
    assert client.post("/clientes", json={"nombre": "   "}).status_code == 422
    resp_null = client.patch(f"/clientes/{cliente_id}", json={"nombre": None})
    assert resp_null.status_code == 422
    assert resp_null.json()["error"]["codigo"] == "MD-CORE-001"


def test_soft_delete_cliente_no_afecta_ventas_historicas(
    client: TestClient, db_session: Session
) -> None:
    """DELETE /clientes/{id} aplica Soft Delete (204) preservando intactas sus ventas históricas."""
    ventas_antes = db_session.execute(
        text("SELECT COUNT(*) FROM ventas WHERE cliente_id = 1")
    ).scalar_one()
    assert ventas_antes > 0

    resp_delete = client.delete("/clientes/1")
    assert resp_delete.status_code == 204

    eliminado_en = db_session.execute(
        text("SELECT eliminado_en FROM clientes WHERE id = 1")
    ).scalar_one()
    assert eliminado_en is not None

    # Las ventas históricas asociadas permanecen intactas
    ventas_despues = db_session.execute(
        text("SELECT COUNT(*) FROM ventas WHERE cliente_id = 1")
    ).scalar_one()
    assert ventas_despues == ventas_antes

    # Ya no figura en búsquedas ni GET por ID
    assert client.get("/clientes?q=Lucía").json() == []
    resp_get = client.get("/clientes/1")
    assert resp_get.status_code == 404
    assert resp_get.json()["error"]["codigo"] == "MD-CLIC-001"


def test_cliente_inexistente_o_desactivado_retorna_404_md_clic_001(
    client: TestClient,
) -> None:
    """IDs inexistentes o soft-deleted (id=10) devuelven 404 MD-CLIC-001."""
    for cliente_id in (10, 999999):
        for resp in (
            client.get(f"/clientes/{cliente_id}"),
            client.patch(f"/clientes/{cliente_id}", json={"notas": "test"}),
            client.delete(f"/clientes/{cliente_id}"),
        ):
            assert resp.status_code == 404
            body = resp.json()
            assert body["error"]["codigo"] == "MD-CLIC-001"
            assert (
                body["error"]["mensaje"]
                == "El cliente seleccionado no existe o fue desactivado."
            )
