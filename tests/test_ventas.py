from decimal import Decimal

from fastapi.testclient import TestClient


def _crear_producto_test(
    client: TestClient,
    sku: str,
    nombre: str,
    precio_venta: str,
    stock_actual: str,
) -> dict:
    """Crea un producto de prueba dentro de la transacción aislada del test."""
    productos = client.get("/productos").json()
    categoria_id = productos[0]["categoria_id"] if productos else 1

    response = client.post(
        "/productos",
        json={
            "sku": sku,
            "nombre": nombre,
            "tipo": "elaborado",
            "categoria_id": categoria_id,
            "precio_venta": precio_venta,
            "costo_unitario": "5000.00",
            "stock_actual": stock_actual,
            "stock_minimo": "2.0000",
            "unidad_medida": "docena",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_crear_venta_exitosa_y_descuento_stock(client: TestClient) -> None:
    """POST /ventas devuelve 201, cuadra base_imponible + iva_21 == total y descuenta stock."""
    producto = _crear_producto_test(
        client,
        sku="TEST-VTA-001",
        nombre="Docena Empanadas Test Venta",
        precio_venta="14400.00",
        stock_actual="10.0000",
    )
    producto_id = producto["id"]
    stock_inicial = Decimal(producto["stock_actual"])
    precio_unitario = Decimal(producto["precio_venta"])
    cantidad_vendida = Decimal("2.0000")

    payload = {
        "cliente_id": None,
        "tipo_comprobante": "Factura B",
        "condicion_iva_receptor": "Consumidor Final",
        "metodo_pago": "efectivo",
        "clave_idempotencia": "TEST-IDEMP-VENTA-EXITO-001",
        "observaciones": "Venta de prueba automatizada",
        "items": [{"producto_id": producto_id, "cantidad": str(cantidad_vendida)}],
    }

    response = client.post("/ventas", json=payload)

    assert response.status_code == 201
    data = response.json()
    total_esperado = (precio_unitario * cantidad_vendida).quantize(Decimal("0.01"))

    assert Decimal(data["total"]) == total_esperado
    assert Decimal(data["base_imponible"]) + Decimal(data["iva_21"]) == Decimal(data["total"])
    assert len(data["items"]) == 1
    assert Decimal(data["items"][0]["precio_unitario"]) == precio_unitario

    # Verificar que stock_actual disminuyó exactamente la cantidad vendida
    prod_despues = client.get(f"/productos/{producto_id}").json()
    assert Decimal(prod_despues["stock_actual"]) == stock_inicial - cantidad_vendida

    # Verificar lectura por GET /ventas/{venta_id}
    consulta = client.get(f"/ventas/{data['id']}")
    assert consulta.status_code == 200
    assert consulta.json()["numero_comprobante"] == data["numero_comprobante"]


def test_venta_idempotencia_duplicada(client: TestClient) -> None:
    """Enviar dos veces la misma clave_idempotencia devuelve 201 y luego 409 Conflict."""
    producto = _crear_producto_test(
        client,
        sku="TEST-VTA-IDEMP-001",
        nombre="Tarta Test Idempotencia",
        precio_venta="11500.00",
        stock_actual="10.0000",
    )

    payload = {
        "cliente_id": None,
        "tipo_comprobante": "Ticket",
        "condicion_iva_receptor": "Consumidor Final",
        "metodo_pago": "transferencia",
        "clave_idempotencia": "TEST-IDEMP-DUPLICADA-001",
        "items": [{"producto_id": producto["id"], "cantidad": "1.0000"}],
    }

    primera = client.post("/ventas", json=payload)
    assert primera.status_code == 201

    segunda = client.post("/ventas", json=payload)
    assert segunda.status_code == 409

    # El stock solo debe haberse descontado una vez
    prod_despues = client.get(f"/productos/{producto['id']}").json()
    assert Decimal(prod_despues["stock_actual"]) == Decimal("9.0000")


def test_venta_stock_insuficiente_hace_rollback(client: TestClient) -> None:
    """Una venta con un ítem válido y otro con cantidad 99999 devuelve 400 y revierte el primer descuento."""
    # Creamos prod_1 primero y prod_2 después para garantizar prod_1.id < prod_2.id:
    # así VentaService descuenta prod_1 primero y luego falla en prod_2, probando el rollback real.
    prod_1 = _crear_producto_test(
        client,
        sku="TEST-VTA-RB-001",
        nombre="Producto Valido Rollback",
        precio_venta="10000.00",
        stock_actual="10.0000",
    )
    prod_2 = _crear_producto_test(
        client,
        sku="TEST-VTA-RB-002",
        nombre="Producto Sin Stock Suficiente",
        precio_venta="12000.00",
        stock_actual="5.0000",
    )
    assert prod_1["id"] < prod_2["id"]

    stock_inicial_1 = Decimal(prod_1["stock_actual"])
    stock_inicial_2 = Decimal(prod_2["stock_actual"])

    payload = {
        "cliente_id": None,
        "tipo_comprobante": "Factura B",
        "condicion_iva_receptor": "Consumidor Final",
        "metodo_pago": "debito",
        "clave_idempotencia": "TEST-IDEMP-ROLLBACK-001",
        "items": [
            {"producto_id": prod_1["id"], "cantidad": "2.0000"},
            {"producto_id": prod_2["id"], "cantidad": "99999.0000"},
        ],
    }

    response = client.post("/ventas", json=payload)
    assert response.status_code == 400

    # El stock del primer ítem NO debe haber cambiado tras el rollback ACID
    prod_1_despues = client.get(f"/productos/{prod_1['id']}").json()
    prod_2_despues = client.get(f"/productos/{prod_2['id']}").json()
    assert Decimal(prod_1_despues["stock_actual"]) == stock_inicial_1
    assert Decimal(prod_2_despues["stock_actual"]) == stock_inicial_2
