from urllib.parse import unquote

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session


def test_listar_plantillas_seed_excluye_desactivada_y_filtra_evento(
    client: TestClient, db_session: Session
) -> None:
    """Verifica 4 registros semilla (3 activas + 1 desactivada id=4) y filtro por evento."""
    total_bd = db_session.execute(
        text("SELECT COUNT(*) FROM plantillas_whatsapp")
    ).scalar_one()
    assert total_bd == 4

    resp = client.get("/plantillas-whatsapp")
    assert resp.status_code == 200
    activas = resp.json()
    assert len(activas) == 3
    assert all(p["eliminado_en"] is None for p in activas)
    assert all(p["nombre"] != "Plantilla Vieja Navidad" for p in activas)

    confirmaciones = client.get("/plantillas-whatsapp?evento=CONFIRMACION").json()
    assert len(confirmaciones) == 1
    assert confirmaciones[0]["nombre"] == "Confirmación de Pedido"


def test_crud_plantillas_conflicto_md_conf_001_y_soft_delete(
    client: TestClient, db_session: Session
) -> None:
    """Valida POST (201), duplicado (409 MD-CONF-001), PATCH (200) y Soft Delete (204 -> 404)."""
    # Duplicado contra nombre del seed (case-insensitive) -> 409 MD-CONF-001
    dup = client.post(
        "/plantillas-whatsapp",
        json={
            "nombre": "confirmación de pedido",
            "evento": "CONFIRMACION",
            "contenido": "Hola {cliente}",
        },
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["codigo"] == "MD-CONF-001"
    assert (
        dup.json()["error"]["mensaje"]
        == "Ya existe una plantilla de WhatsApp con ese nombre."
    )

    # Alta válida
    creada = client.post(
        "/plantillas-whatsapp",
        json={
            "nombre": "  Aviso Demora  ",
            "evento": "OTRO",
            "contenido": "Hola {cliente}, tu pedido ({detalle}) demorará 15 minutos.",
        },
    )
    assert creada.status_code == 201
    plantilla_id = creada.json()["id"]
    assert creada.json()["nombre"] == "Aviso Demora"

    # PATCH válido y conflicto de nombre en PATCH
    patch_ok = client.patch(
        f"/plantillas-whatsapp/{plantilla_id}",
        json={"contenido": "Hola {cliente}, ya estamos preparando: {detalle}."},
    )
    assert patch_ok.status_code == 200
    assert "preparando" in patch_ok.json()["contenido"]

    patch_dup = client.patch(
        f"/plantillas-whatsapp/{plantilla_id}",
        json={"nombre": "Pedido Listo"},
    )
    assert patch_dup.status_code == 409
    assert patch_dup.json()["error"]["codigo"] == "MD-CONF-001"

    # Soft Delete -> 204 y desaparece de activas
    del_resp = client.delete(f"/plantillas-whatsapp/{plantilla_id}")
    assert del_resp.status_code == 204

    eliminado_en = db_session.execute(
        text("SELECT eliminado_en FROM plantillas_whatsapp WHERE id = :id"),
        {"id": plantilla_id},
    ).scalar_one()
    assert eliminado_en is not None

    get_404 = client.get(f"/plantillas-whatsapp/{plantilla_id}")
    assert get_404.status_code == 404
    assert get_404.json()["error"]["codigo"] == "MD-CORE-004"

    ids_activos = [p["id"] for p in client.get("/plantillas-whatsapp").json()]
    assert plantilla_id not in ids_activos


def test_renderizador_interpola_variables_manuales_desde_venta_y_genera_wa_me(
    client: TestClient,
) -> None:
    """Interpola {cliente}, {detalle} y {total}, arma wa.me y evita doble interpolación."""
    # 1. Render directo con datos explícitos y teléfono con formato
    resp_manual = client.post(
        "/plantillas-whatsapp/1/renderizar",
        json={
            "cliente": "Lucía Fernández",
            "detalle": "1x Docena Empanadas de Carne, 1x Coca-Cola 1.5L",
            "total": "18000.00",
            "whatsapp": "+54 9 2923 501001",
        },
    )
    assert resp_manual.status_code == 200
    body = resp_manual.json()
    esperado = (
        "Hola Lucía Fernández! Recibimos tu pedido en May Delicias: "
        "1x Docena Empanadas de Carne, 1x Coca-Cola 1.5L. Total: $18000.00. ¡Gracias!"
    )
    assert body["mensaje_renderizado"] == esperado
    assert body["whatsapp_url"].startswith("https://wa.me/5492923501001?text=")
    assert unquote(body["whatsapp_url"].split("?text=", 1)[1]) == esperado

    # 2. Render automático desde un pedido real (venta_id=2 del seed: cliente 2 + 2 ítems)
    resp_venta = client.post(
        "/plantillas-whatsapp/1/renderizar",
        json={"venta_id": 2},
    )
    assert resp_venta.status_code == 200
    body_venta = resp_venta.json()
    assert "Martín Gómez" in body_venta["mensaje_renderizado"]
    assert "Docena Empanadas de Carne" in body_venta["mensaje_renderizado"]
    assert "Coca-Cola 1.5L" in body_venta["mensaje_renderizado"]
    assert "{cliente}" not in body_venta["mensaje_renderizado"]
    assert "{detalle}" not in body_venta["mensaje_renderizado"]
    assert "{total}" not in body_venta["mensaje_renderizado"]
    assert body_venta["whatsapp_url"].startswith("https://wa.me/5492923501002?text=")

    # 3. Sin teléfono genera enlace genérico https://wa.me/?text=... y sin doble interpolación
    resp_seguro = client.post(
        "/plantillas-whatsapp/1/renderizar",
        json={
            "cliente": "{total}",
            "detalle": "1x Tarta",
            "total": "11000.00",
        },
    )
    assert resp_seguro.status_code == 200
    assert resp_seguro.json()["mensaje_renderizado"].startswith("Hola {total}!")
    assert resp_seguro.json()["whatsapp_url"].startswith("https://wa.me/?text=")

    # 4. Plantilla desactivada (id=4) o venta inexistente -> 404 MD-CORE-004
    assert (
        client.post(
            "/plantillas-whatsapp/4/renderizar", json={"cliente": "Test"}
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/plantillas-whatsapp/1/renderizar", json={"venta_id": 999999}
        ).status_code
        == 404
    )
