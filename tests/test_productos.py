from decimal import Decimal

from fastapi.testclient import TestClient


def _obtener_categoria_activa_id(client: TestClient) -> int:
    """Obtiene una categoria_id activa existente del catálogo seed."""
    productos = client.get("/productos").json()
    return productos[0]["categoria_id"] if productos else 1


def test_listar_productos_activos(client: TestClient) -> None:
    """GET /productos debe devolver 200 OK y una lista no vacía de productos activos."""
    response = client.get("/productos")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0
    assert all(item["eliminado_en"] is None for item in data)


def test_crear_producto_y_conflicto_sku(client: TestClient) -> None:
    """POST /productos crea con 201 y repetir el mismo SKU devuelve 409 Conflict."""
    categoria_id = _obtener_categoria_activa_id(client)
    payload = {
        "sku": "TEST-SKU-CONFLICTO-001",
        "nombre": "Empanada de Humita Test",
        "descripcion": "Producto creado por test automatizado",
        "tipo": "elaborado",
        "categoria_id": categoria_id,
        "precio_venta": "14500.00",
        "costo_unitario": "6200.00",
        "stock_actual": "15.0000",
        "stock_minimo": "3.0000",
        "unidad_medida": "docena",
    }

    respuesta_creacion = client.post("/productos", json=payload)
    assert respuesta_creacion.status_code == 201
    creado = respuesta_creacion.json()
    assert creado["sku"] == payload["sku"]
    assert Decimal(creado["precio_venta"]) == Decimal("14500.00")
    assert creado["eliminado_en"] is None

    respuesta_duplicado = client.post("/productos", json=payload)
    assert respuesta_duplicado.status_code == 409


def test_soft_delete_oculta_producto(client: TestClient) -> None:
    """DELETE /productos/{id} devuelve 204 y luego GET /productos/{id} devuelve 404."""
    categoria_id = _obtener_categoria_activa_id(client)
    payload = {
        "sku": "TEST-SKU-SOFTDEL-001",
        "nombre": "Tarta Caprese Temporal",
        "tipo": "elaborado",
        "categoria_id": categoria_id,
        "precio_venta": "12000.00",
        "stock_actual": "5.0000",
        "stock_minimo": "1.0000",
        "unidad_medida": "unidad",
    }

    creado = client.post("/productos", json=payload)
    assert creado.status_code == 201
    producto_id = creado.json()["id"]

    respuesta_delete = client.delete(f"/productos/{producto_id}")
    assert respuesta_delete.status_code == 204

    respuesta_get = client.get(f"/productos/{producto_id}")
    assert respuesta_get.status_code == 404

    ids_activos = [p["id"] for p in client.get("/productos").json()]
    assert producto_id not in ids_activos
