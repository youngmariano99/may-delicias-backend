from decimal import Decimal
from typing import get_args

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.producto import ProductoCreate, ProductoResponse, ProductoUpdate


def test_schemas_producto_usan_decimal_estricto() -> None:
    """Verificación técnica: todos los campos monetarios y de rendimiento están tipados como Decimal."""
    campos_numericos = (
        "precio_venta",
        "costo_unitario_manual",
        "rinde_unidades",
        "stock_actual",
    )
    for schema_cls in (ProductoCreate, ProductoUpdate, ProductoResponse):
        for campo in campos_numericos:
            anotacion = schema_cls.model_fields[campo].annotation
            tipos = get_args(anotacion) or (anotacion,)
            assert Decimal in tipos, f"{schema_cls.__name__}.{campo} debe usar Decimal"
            assert float not in tipos, f"{schema_cls.__name__}.{campo} no puede usar float"


def test_listar_productos_activos(client: TestClient) -> None:
    """GET /productos devuelve 200 OK con productos activos del seed (excluye soft-deleted)."""
    response = client.get("/productos")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 7
    assert all(item["eliminado_en"] is None for item in data)
    skus = [item["sku"] for item in data]
    assert "EMP-CAR-12" in skus
    assert "BEB-COC-15" in skus
    assert "EMP-HUM-12" not in skus

    # Filtro por categoría activa (id=3 -> Bebidas con controla_stock=True)
    bebidas = client.get("/productos?categoria_id=3").json()
    assert len(bebidas) >= 2
    assert all(item["categoria_id"] == 3 for item in bebidas)
    assert all(item["controla_stock"] is True for item in bebidas)


def test_alta_rapida_sin_receta_y_controla_stock_false_por_defecto(
    client: TestClient,
) -> None:
    """Alta rápida sin receta ni rinde_unidades crea con 201 y controla_stock=False por defecto."""
    payload = {
        "sku": "TEST-RAPIDO-001",
        "nombre": "Docena Empanadas de Verdura",
        "categoria_id": 1,
        "precio_venta": "14200.00",
        "costo_unitario_manual": "5800.00",
    }

    resp = client.post("/productos", json=payload)
    assert resp.status_code == 201
    creado = resp.json()
    assert creado["sku"] == "TEST-RAPIDO-001"
    assert Decimal(creado["precio_venta"]) == Decimal("14200.00")
    assert Decimal(creado["costo_unitario_manual"]) == Decimal("5800.00")
    assert creado["rinde_unidades"] is None
    assert creado["controla_stock"] is False
    assert Decimal(creado["stock_actual"]) == Decimal("0.0000")
    assert creado["eliminado_en"] is None


def test_crear_y_editar_producto_con_controla_stock_y_rinde(client: TestClient) -> None:
    """Valida controla_stock=True, rinde_unidades y actualizaciones parciales PATCH."""
    creado = client.post(
        "/productos",
        json={
            "sku": "TEST-STOCK-001",
            "nombre": "Agua Saborizada 1.5L",
            "categoria_id": 3,
            "precio_venta": "2800.00",
            "costo_unitario_manual": "1400.00",
            "rinde_unidades": "1.0000",
            "controla_stock": True,
            "stock_actual": "12.0000",
        },
    )
    assert creado.status_code == 201
    prod_id = creado.json()["id"]
    assert creado.json()["controla_stock"] is True
    assert Decimal(creado.json()["rinde_unidades"]) == Decimal("1.0000")

    patch_resp = client.patch(
        f"/productos/{prod_id}",
        json={
            "precio_venta": "3100.00",
            "controla_stock": False,
            "rinde_unidades": None,
        },
    )
    assert patch_resp.status_code == 200
    actualizado = patch_resp.json()
    assert Decimal(actualizado["precio_venta"]) == Decimal("3100.00")
    assert actualizado["controla_stock"] is False
    assert actualizado["rinde_unidades"] is None

    # rinde_unidades <= 0 o campo NOT NULL en null -> 422 MD-CORE-001
    assert client.patch(f"/productos/{prod_id}", json={"rinde_unidades": "0"}).status_code == 422
    resp_null = client.patch(f"/productos/{prod_id}", json={"precio_venta": None})
    assert resp_null.status_code == 422
    assert resp_null.json()["error"]["codigo"] == "MD-CORE-001"


def test_conflicto_sku_md_prod_001_y_categoria_inactiva_md_prod_002(
    client: TestClient,
) -> None:
    """SKU duplicado devuelve 409 (MD-PROD-001) y categoría inactiva/inexistente 404 (MD-PROD-002)."""
    base_payload = {
        "sku": "TEST-SKU-CONFLICTO-001",
        "nombre": "Empanada de Humita Test",
        "categoria_id": 1,
        "precio_venta": "14500.00",
        "costo_unitario_manual": "6200.00",
    }

    primero = client.post("/productos", json=base_payload)
    assert primero.status_code == 201
    prod_id = primero.json()["id"]

    # Duplicado en POST -> 409 MD-PROD-001
    dup_post = client.post("/productos", json=base_payload)
    assert dup_post.status_code == 409
    assert dup_post.json()["error"]["codigo"] == "MD-PROD-001"
    assert (
        dup_post.json()["error"]["mensaje"]
        == "Ya existe un producto registrado con ese código SKU."
    )

    # Duplicado en PATCH contra SKU del seed -> 409 MD-PROD-001
    dup_patch = client.patch(f"/productos/{prod_id}", json={"sku": "EMP-CAR-12"})
    assert dup_patch.status_code == 409
    assert dup_patch.json()["error"]["codigo"] == "MD-PROD-001"

    # Categoría desactivada (id=4 del seed) o inexistente (999999) -> 404 MD-PROD-002
    for cat_invalida in (4, 999999):
        post_cat = client.post(
            "/productos",
            json={
                "sku": f"TEST-CAT-INV-{cat_invalida}",
                "nombre": "Producto Categoría Inválida",
                "categoria_id": cat_invalida,
                "precio_venta": "1000.00",
            },
        )
        assert post_cat.status_code == 404
        assert post_cat.json()["error"]["codigo"] == "MD-PROD-002"
        assert (
            post_cat.json()["error"]["mensaje"]
            == "La categoría seleccionada no existe o fue desactivada."
        )

        patch_cat = client.patch(
            f"/productos/{prod_id}", json={"categoria_id": cat_invalida}
        )
        assert patch_cat.status_code == 404
        assert patch_cat.json()["error"]["codigo"] == "MD-PROD-002"


def test_soft_delete_oculta_producto(client: TestClient, db_session: Session) -> None:
    """DELETE /productos/{id} devuelve 204, marca eliminado_en y GET posterior devuelve 404 MD-CORE-004."""
    creado = client.post(
        "/productos",
        json={
            "sku": "TEST-SKU-SOFTDEL-001",
            "nombre": "Tarta Caprese Temporal",
            "categoria_id": 2,
            "precio_venta": "12000.00",
        },
    )
    assert creado.status_code == 201
    producto_id = creado.json()["id"]

    respuesta_delete = client.delete(f"/productos/{producto_id}")
    assert respuesta_delete.status_code == 204

    eliminado_en = db_session.execute(
        text("SELECT eliminado_en FROM productos WHERE id = :id"),
        {"id": producto_id},
    ).scalar_one()
    assert eliminado_en is not None

    respuesta_get = client.get(f"/productos/{producto_id}")
    assert respuesta_get.status_code == 404
    assert respuesta_get.json()["error"]["codigo"] == "MD-CORE-004"

    ids_activos = [p["id"] for p in client.get("/productos").json()]
    assert producto_id not in ids_activos
