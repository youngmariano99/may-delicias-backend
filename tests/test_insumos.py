from decimal import Decimal
from typing import get_args

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.insumo import (
    HistorialPrecioInsumoResponse,
    InsumoCreate,
    InsumoResponse,
    InsumoUpdate,
)


def test_schemas_insumo_usan_decimal_estricto() -> None:
    """Todos los montos en esquemas de Insumo e Historial están tipados como Decimal."""
    for schema_cls in (InsumoCreate, InsumoUpdate, InsumoResponse):
        anotacion = schema_cls.model_fields["costo_reposicion"].annotation
        tipos = get_args(anotacion) or (anotacion,)
        assert Decimal in tipos
        assert float not in tipos

    anot_hist = HistorialPrecioInsumoResponse.model_fields["precio_unitario"].annotation
    assert anot_hist is Decimal


def test_listar_insumos_activos(client: TestClient) -> None:
    """GET /insumos devuelve los 8 insumos activos sembrados y soporta filtro por proveedor."""
    resp = client.get("/insumos")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 8
    assert all(i["eliminado_en"] is None for i in data)

    prov_1 = client.get("/insumos?proveedor_habitual_id=1").json()
    assert len(prov_1) >= 2
    assert all(i["proveedor_habitual_id"] == 1 for i in prov_1)


def test_crear_y_actualizar_costo_registra_historial_automatico(
    client: TestClient, db_session: Session
) -> None:
    """POST /insumos y PATCH de costo_reposicion insertan registros inmutables en historial_precios_insumo."""
    payload = {
        "external_id": "TEST-INS-001",
        "nombre": "Morrón Rojo",
        "unidad_medida": "kg",
        "proveedor_habitual_id": 3,
        "costo_reposicion": "3200.50",
    }

    creado_resp = client.post("/insumos", json=payload)
    assert creado_resp.status_code == 201
    creado = creado_resp.json()
    insumo_id = creado["id"]
    assert Decimal(creado["costo_reposicion"]) == Decimal("3200.50")

    # 1er registro automático en historial_precios_insumo
    precios = db_session.execute(
        text(
            "SELECT precio_unitario, proveedor_id FROM historial_precios_insumo "
            "WHERE insumo_id = :id ORDER BY id ASC"
        ),
        {"id": insumo_id},
    ).all()
    assert len(precios) == 1
    assert precios[0][0] == Decimal("3200.50")
    assert precios[0][1] == 3

    # PATCH modificando solo nombre NO debe duplicar historial
    patch_nombre = client.patch(
        f"/insumos/{insumo_id}", json={"nombre": "Morrón Rojo Fresco"}
    )
    assert patch_nombre.status_code == 200
    count_tras_nombre = db_session.execute(
        text("SELECT COUNT(*) FROM historial_precios_insumo WHERE insumo_id = :id"),
        {"id": insumo_id},
    ).scalar_one()
    assert count_tras_nombre == 1

    # PATCH modificando costo_reposicion SÍ debe insertar un 2do registro en historial
    patch_costo = client.patch(
        f"/insumos/{insumo_id}", json={"costo_reposicion": "3650.00"}
    )
    assert patch_costo.status_code == 200
    assert Decimal(patch_costo.json()["costo_reposicion"]) == Decimal("3650.00")

    precios_despues = db_session.execute(
        text(
            "SELECT precio_unitario FROM historial_precios_insumo "
            "WHERE insumo_id = :id ORDER BY id ASC"
        ),
        {"id": insumo_id},
    ).scalars().all()
    assert precios_despues == [Decimal("3200.50"), Decimal("3650.00")]


def test_costo_reposicion_negativo_retorna_422_md_insu_003(client: TestClient) -> None:
    """Un costo_reposicion negativo es rechazado por Pydantic v2 con HTTP 422 (MD-INSU-003)."""
    resp_post = client.post(
        "/insumos",
        json={
            "nombre": "Sal Fina",
            "unidad_medida": "kg",
            "costo_reposicion": "-10.00",
        },
    )
    assert resp_post.status_code == 422
    assert resp_post.json()["error"]["codigo"] == "MD-INSU-003"
    assert (
        resp_post.json()["error"]["mensaje"]
        == "El costo de reposición no puede ser negativo."
    )

    resp_patch = client.patch("/insumos/1", json={"costo_reposicion": "-0.01"})
    assert resp_patch.status_code == 422
    assert resp_patch.json()["error"]["codigo"] == "MD-INSU-003"


def test_external_id_duplicado_y_proveedor_inactivo(client: TestClient) -> None:
    """external_id duplicado devuelve 409 (MD-INSU-001) y proveedor inactivo 404 (MD-INSU-002)."""
    resp_dup = client.post(
        "/insumos",
        json={
            "external_id": "PROV-CAR-01",
            "nombre": "Carne Duplicada",
            "unidad_medida": "kg",
            "costo_reposicion": "9000.00",
        },
    )
    assert resp_dup.status_code == 409
    assert resp_dup.json()["error"]["codigo"] == "MD-INSU-001"

    # Proveedor 4 está soft-deleted en db/02_seed.sql
    resp_prov = client.post(
        "/insumos",
        json={
            "nombre": "Condimento X",
            "unidad_medida": "kg",
            "proveedor_habitual_id": 4,
            "costo_reposicion": "1500.00",
        },
    )
    assert resp_prov.status_code == 404
    assert resp_prov.json()["error"]["codigo"] == "MD-INSU-002"


def test_delete_insumo_en_receta_activa_bloquea_409_md_insu_005_y_libre_aplica_soft_delete(
    client: TestClient, db_session: Session
) -> None:
    """Insumo vinculado a receta activa responde 409 (MD-INSU-005); insumo libre aplica Soft Delete (204)."""
    # Insumo 1 ('Carne Picada Especial') está vinculado a producto activo 1 en receta_insumos
    resp_bloqueado = client.delete("/insumos/1")
    assert resp_bloqueado.status_code == 409
    assert resp_bloqueado.json()["error"]["codigo"] == "MD-INSU-005"
    assert (
        resp_bloqueado.json()["error"]["mensaje"]
        == "No se puede desactivar el insumo porque está vinculado a recetas activas."
    )

    # Insumo 2 ('Suprema de Pollo') no está vinculado a ninguna receta en el seed -> 204 Soft Delete
    resp_ok = client.delete("/insumos/2")
    assert resp_ok.status_code == 204

    eliminado_en = db_session.execute(
        text("SELECT eliminado_en FROM insumos WHERE id = 2")
    ).scalar_one()
    assert eliminado_en is not None

    assert client.get("/insumos/2").status_code == 404
    assert client.get("/insumos/2").json()["error"]["codigo"] == "MD-CORE-004"
