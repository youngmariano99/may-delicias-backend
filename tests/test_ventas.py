from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.venta import MovimientoStock, Venta, VentaItem


def test_venta_default_ticket_x_congela_precio_y_costo_y_respeta_controla_stock(
    client: TestClient, db_session: Session
) -> None:
    """POST /ventas usa TICKET_X (IVA 0), congela precio/costo y descuenta stock solo si controla_stock=True."""
    # Producto 1: Empanadas de Carne (controla_stock=False, stock_actual=0, precio=14500, costo_vigente=7681.99)
    # Producto 5: Coca-Cola 1.5L (controla_stock=True, stock_actual=24, precio=3500, costo_vigente=2100.00)
    stock_coca_antes = Decimal(client.get("/productos/5").json()["stock_actual"])

    payload = {
        "clave_idempotencia": "TEST-IDEMP-VENTA-MIXTA-001",
        "cliente_id": 1,
        "canal_origen": "WHATSAPP",
        "estado_pedido": "PENDIENTE",
        "estado_pago": "PAGADO",
        "medio_pago": "MERCADO_PAGO",
        "observaciones": "Empanadas sin control de stock + bebida con stock",
        "items": [
            {"producto_id": 1, "cantidad": "1.0000"},
            {"producto_id": 5, "cantidad": "2.0000"},
        ],
    }

    response = client.post("/ventas", json=payload)
    assert response.status_code == 201
    data = response.json()
    venta_id = data["id"]

    # Default TICKET_X con base_imponible = total e iva_21 = 0.00
    assert data["tipo_comprobante"] == "TICKET_X"
    assert Decimal(data["total"]) == Decimal("21500.00")
    assert Decimal(data["base_imponible"]) == Decimal("21500.00")
    assert Decimal(data["iva_21"]) == Decimal("0.00")

    # Congelamiento de precio_unitario y costo_unitario obtenido de CosteoService
    items_por_prod = {item["producto_id"]: item for item in data["items"]}
    assert Decimal(items_por_prod[1]["precio_unitario"]) == Decimal("14500.00")
    assert Decimal(items_por_prod[1]["costo_unitario"]) == Decimal("7681.99")
    assert Decimal(items_por_prod[5]["precio_unitario"]) == Decimal("3500.00")
    assert Decimal(items_por_prod[5]["costo_unitario"]) == Decimal("2100.00")

    # Producto 1 (controla_stock=False) se vendió con stock 0 sin bloquear ni descontar
    assert Decimal(client.get("/productos/1").json()["stock_actual"]) == Decimal("0.0000")

    # Producto 5 (controla_stock=True) descontó 2 unidades atómicamente
    assert Decimal(client.get("/productos/5").json()["stock_actual"]) == (
        stock_coca_antes - Decimal("2.0000")
    )

    # movimientos_stock tiene SOLO el movimiento SALIDA del producto con controla_stock=True
    movimientos = list(
        db_session.scalars(
            select(MovimientoStock).where(MovimientoStock.venta_id == venta_id)
        ).all()
    )
    assert len(movimientos) == 1
    assert movimientos[0].producto_id == 5
    assert movimientos[0].tipo == "SALIDA"
    assert movimientos[0].cantidad == Decimal("-2.0000")

    # GET /ventas/{id} devuelve la misma venta congelada
    consulta = client.get(f"/ventas/{venta_id}")
    assert consulta.status_code == 200
    assert consulta.json()["clave_idempotencia"] == "TEST-IDEMP-VENTA-MIXTA-001"


def test_venta_arca_factura_b_desglosa_iva_21(client: TestClient) -> None:
    """Compatibilidad ARCA: FACTURA_B desglosa base_imponible + iva_21 == total en Decimal."""
    payload = {
        "clave_idempotencia": "TEST-IDEMP-ARCA-FB-001",
        "cliente_ocasional_nombre": "Cliente Mostrador ARCA",
        "canal_origen": "MOSTRADOR",
        "medio_pago": "EFECTIVO",
        "tipo_comprobante": "FACTURA_B",
        "items": [{"producto_id": 1, "cantidad": "1.0000"}],
    }
    response = client.post("/ventas", json=payload)
    assert response.status_code == 201
    data = response.json()

    assert data["tipo_comprobante"] == "FACTURA_B"
    assert Decimal(data["total"]) == Decimal("14500.00")
    assert Decimal(data["base_imponible"]) == Decimal("11983.47")
    assert Decimal(data["iva_21"]) == Decimal("2516.53")
    assert Decimal(data["base_imponible"]) + Decimal(data["iva_21"]) == Decimal(
        data["total"]
    )


def test_venta_idempotencia_duplicada_retorna_409_md_vent_001(
    client: TestClient, db_session: Session
) -> None:
    """Repetir clave_idempotencia devuelve 409 MD-VENT-001 sin duplicar venta ni descontar stock dos veces."""
    stock_antes = Decimal(client.get("/productos/5").json()["stock_actual"])
    ventas_antes = db_session.scalar(select(func.count(Venta.id)))
    assert ventas_antes is not None

    payload = {
        "clave_idempotencia": "TEST-IDEMP-DUP-001",
        "medio_pago": "TRANSFERENCIA",
        "items": [{"producto_id": 5, "cantidad": "1.0000"}],
    }

    assert client.post("/ventas", json=payload).status_code == 201
    assert db_session.scalar(select(func.count(Venta.id))) == ventas_antes + 1

    segunda = client.post("/ventas", json=payload)
    assert segunda.status_code == 409
    assert segunda.json()["error"]["codigo"] == "MD-VENT-001"
    assert (
        segunda.json()["error"]["mensaje"]
        == "Este pedido ya fue registrado anteriormente."
    )

    # También rechaza clave ya existente en el seed
    resp_seed_dup = client.post(
        "/ventas",
        json={
            "clave_idempotencia": "seed-venta-0001",
            "items": [{"producto_id": 1, "cantidad": "1"}],
        },
    )
    assert resp_seed_dup.status_code == 409
    assert resp_seed_dup.json()["error"]["codigo"] == "MD-VENT-001"

    db_session.expire_all()
    assert db_session.scalar(select(func.count(Venta.id))) == ventas_antes + 1
    assert Decimal(client.get("/productos/5").json()["stock_actual"]) == (
        stock_antes - Decimal("1.0000")
    )


def test_venta_cliente_ocasional_sin_cliente_id_responde_201(
    client: TestClient, db_session: Session
) -> None:
    """Venta con cliente_id=None y cliente_ocasional_nombre informado se registra con HTTP 201."""
    payload = {
        "clave_idempotencia": "TEST-IDEMP-OCASIONAL-001",
        "cliente_id": None,
        "cliente_ocasional_nombre": "  Carlos Mostrador  ",
        "canal_origen": "MOSTRADOR",
        "medio_pago": "EFECTIVO",
        "estado_pago": "PAGADO",
        "items": [{"producto_id": 1, "cantidad": "1.0000"}],
    }
    response = client.post("/ventas", json=payload)
    assert response.status_code == 201
    data = response.json()

    assert data["cliente_id"] is None
    assert data["cliente_ocasional_nombre"] == "Carlos Mostrador"
    assert data["canal_origen"] == "MOSTRADOR"
    assert data["tipo_comprobante"] == "TICKET_X"

    venta_bd = db_session.scalar(select(Venta).where(Venta.id == data["id"]))
    assert venta_bd is not None
    assert venta_bd.cliente_id is None
    assert venta_bd.cliente_ocasional_nombre == "Carlos Mostrador"


def test_venta_congelamiento_historico_inmutable_tras_subir_insumo_y_producto(
    client: TestClient, db_session: Session
) -> None:
    """Subir el precio del insumo y del producto NO altera precio_unitario ni costo_unitario históricos."""
    resp_v1 = client.post(
        "/ventas",
        json={
            "clave_idempotencia": "TEST-IDEMP-CONGELAMIENTO-V1",
            "cliente_ocasional_nombre": "Cliente Histórico",
            "items": [{"producto_id": 1, "cantidad": "2.0000"}],
        },
    )
    assert resp_v1.status_code == 201
    v1_id = resp_v1.json()["id"]
    item_v1 = resp_v1.json()["items"][0]
    assert Decimal(item_v1["precio_unitario"]) == Decimal("14500.00")
    assert Decimal(item_v1["costo_unitario"]) == Decimal("7681.99")

    # Aumentamos el costo del insumo Carne Picada (id=1: 9500 -> 12000) y el precio del producto (14500 -> 18500)
    assert (
        client.patch("/insumos/1", json={"costo_reposicion": "12000.00"}).status_code
        == 200
    )
    assert (
        client.patch("/productos/1", json={"precio_venta": "18500.00"}).status_code
        == 200
    )

    # La venta histórica V1 conserva intactos precio_unitario y costo_unitario (API y BD)
    v1_despues = client.get(f"/ventas/{v1_id}").json()
    assert Decimal(v1_despues["items"][0]["precio_unitario"]) == Decimal("14500.00")
    assert Decimal(v1_despues["items"][0]["costo_unitario"]) == Decimal("7681.99")

    db_session.expire_all()
    item_bd = db_session.scalar(select(VentaItem).where(VentaItem.venta_id == v1_id))
    assert item_bd is not None
    assert item_bd.precio_unitario == Decimal("14500.00")
    assert item_bd.costo_unitario == Decimal("7681.99")

    # Una nueva venta V2 sí congela el precio y costo recalculados
    resp_v2 = client.post(
        "/ventas",
        json={
            "clave_idempotencia": "TEST-IDEMP-CONGELAMIENTO-V2",
            "cliente_ocasional_nombre": "Cliente Nuevo Precio",
            "items": [{"producto_id": 1, "cantidad": "1.0000"}],
        },
    )
    assert resp_v2.status_code == 201
    item_v2 = resp_v2.json()["items"][0]
    assert Decimal(item_v2["precio_unitario"]) == Decimal("18500.00")
    # ((2/0.85)*12000 + 2000 + 5800 + 575) / 4 = 9152.5735... -> 9152.57
    assert Decimal(item_v2["costo_unitario"]) == Decimal("9152.57")


def test_venta_stock_insuficiente_hace_rollback_acid_md_vent_003(
    client: TestClient, db_session: Session
) -> None:
    """Fallo de stock en el segundo ítem (controla_stock=True) revierte stock, venta, items y kardex."""
    stock_coca_antes = Decimal(client.get("/productos/5").json()["stock_actual"])
    stock_agua_antes = Decimal(client.get("/productos/6").json()["stock_actual"])
    ventas_antes = db_session.scalar(select(func.count(Venta.id)))
    items_antes = db_session.scalar(select(func.count(VentaItem.id)))
    movs_antes = db_session.scalar(select(func.count(MovimientoStock.id)))

    payload = {
        "clave_idempotencia": "TEST-IDEMP-ROLLBACK-STOCK-001",
        "medio_pago": "EFECTIVO",
        "items": [
            {"producto_id": 5, "cantidad": "2.0000"},
            {"producto_id": 6, "cantidad": "99999.0000"},
        ],
    }

    response = client.post("/ventas", json=payload)
    assert response.status_code == 400
    assert response.json()["error"]["codigo"] == "MD-VENT-003"

    # Rollback ACID completo: ni stock, ni ventas, ni venta_items, ni movimientos_stock cambiaron
    db_session.expire_all()
    assert Decimal(client.get("/productos/5").json()["stock_actual"]) == stock_coca_antes
    assert Decimal(client.get("/productos/6").json()["stock_actual"]) == stock_agua_antes
    assert db_session.scalar(select(func.count(Venta.id))) == ventas_antes
    assert db_session.scalar(select(func.count(VentaItem.id))) == items_antes
    assert db_session.scalar(select(func.count(MovimientoStock.id))) == movs_antes


def test_venta_validaciones_negocio_sena_items_cliente_y_medio_pago(
    client: TestClient,
) -> None:
    """Valida MD-VENT-002 (ítems vacíos), MD-VENT-004 (seña > total), MD-CLIC-001 y MD-CLIC-003."""
    resp_vacio = client.post(
        "/ventas",
        json={"clave_idempotencia": "TEST-VACIO-001", "items": []},
    )
    assert resp_vacio.status_code == 400
    assert resp_vacio.json()["error"]["codigo"] == "MD-VENT-002"

    stock_coca_antes = Decimal(client.get("/productos/5").json()["stock_actual"])
    resp_sena = client.post(
        "/ventas",
        json={
            "clave_idempotencia": "TEST-SENA-EXCESO-001",
            "estado_pago": "SENA",
            "medio_pago": "CUENTA_DNI",
            "monto_sena": "99999.00",
            "items": [{"producto_id": 5, "cantidad": "1.0000"}],
        },
    )
    assert resp_sena.status_code == 400
    assert resp_sena.json()["error"]["codigo"] == "MD-VENT-004"
    # Rollback revirtió el descuento de stock de Coca-Cola
    assert Decimal(client.get("/productos/5").json()["stock_actual"]) == stock_coca_antes

    resp_medio = client.post(
        "/ventas",
        json={
            "clave_idempotencia": "TEST-MEDIO-INV-001",
            "medio_pago": "BITCOIN",
            "items": [{"producto_id": 1, "cantidad": "1"}],
        },
    )
    assert resp_medio.status_code == 422
    assert resp_medio.json()["error"]["codigo"] == "MD-CLIC-003"

    resp_cliente = client.post(
        "/ventas",
        json={
            "clave_idempotencia": "TEST-CLI-INACTIVO-001",
            "cliente_id": 10,
            "items": [{"producto_id": 1, "cantidad": "1"}],
        },
    )
    assert resp_cliente.status_code == 404
    assert resp_cliente.json()["error"]["codigo"] == "MD-CLIC-001"

    resp_get_404 = client.get("/ventas/999999")
    assert resp_get_404.status_code == 404
    assert resp_get_404.json()["error"]["codigo"] == "MD-CORE-004"
