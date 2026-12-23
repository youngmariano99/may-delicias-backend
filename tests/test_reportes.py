from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import get_args

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.reportes import (
    ProductoRankingItemResponse,
    ResumenFinancieroResponse,
)


def _rango_completo_seed(db_session: Session) -> tuple[date, date]:
    """Calcula un rango que cubre todas las ventas y compras sembradas."""
    min_max = db_session.execute(
        text(
            """
            SELECT
                LEAST(
                    COALESCE((SELECT MIN(creado_en::date) FROM ventas), CURRENT_DATE),
                    COALESCE((SELECT MIN(fecha) FROM compras), CURRENT_DATE)
                ) AS d_min,
                GREATEST(
                    COALESCE((SELECT MAX(creado_en::date) FROM ventas), CURRENT_DATE),
                    COALESCE((SELECT MAX(fecha) FROM compras), CURRENT_DATE)
                ) AS d_max
            """
        )
    ).mappings().one()
    return min_max["d_min"] - timedelta(days=1), min_max["d_max"] + timedelta(days=1)


def test_resumen_seed_cuadra_con_costo_congelado_notas_credito_y_compras(
    client: TestClient, db_session: Session
) -> None:
    """GET /reportes/resumen cuadra al centavo sobre las 30 ventas, 2 NC y 8 compras semilla."""
    desde, hasta = _rango_completo_seed(db_session)
    resp = client.get(
        f"/reportes/resumen?desde={desde.isoformat()}&hasta={hasta.isoformat()}"
    )
    assert resp.status_code == 200
    data = resp.json()

    assert data["cantidad_ventas"] == 30
    assert data["cantidad_compras"] == 8
    assert Decimal(data["total_notas_credito"]) == Decimal("21500.00")

    # Cuadratura directa contra PostgreSQL
    ventas_brutas_bd = Decimal(
        db_session.execute(text("SELECT SUM(total) FROM ventas")).scalar_one()
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    costo_hist_bd = Decimal(
        db_session.execute(
            text(
                """
                SELECT SUM(vi.cantidad * vi.costo_unitario)
                FROM venta_items vi
                INNER JOIN ventas v ON v.id = vi.venta_id
                WHERE v.estado_pedido <> 'CANCELADO'
                """
            )
        ).scalar_one()
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    compras_bd = Decimal(
        db_session.execute(text("SELECT SUM(monto_total) FROM compras")).scalar_one()
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    assert Decimal(data["ventas_brutas"]) == ventas_brutas_bd
    assert Decimal(data["costo_historico_vendido"]) == costo_hist_bd
    assert Decimal(data["total_compras"]) == compras_bd
    assert Decimal(data["saldo_pendiente_cobro"]) > Decimal("0.00")
    assert Decimal(data["ganancia_bruta_historica"]) == (
        Decimal(data["ventas_cobradas_netas"]) - costo_hist_bd
    )
    assert Decimal(data["ganancia_neta_estimada"]) == (
        Decimal(data["ventas_cobradas_netas"]) - compras_bd
    )


def test_resumen_sin_duplicacion_por_cardinalidad_multiples_items_y_notas_credito(
    client: TestClient,
) -> None:
    """Una venta con 2 ítems y 2 notas de crédito no duplica ventas, NC ni costo histórico."""
    hoy = datetime.now(UTC).date().isoformat()
    base = client.get(f"/reportes/resumen?desde={hoy}&hasta={hoy}").json()

    # 1 venta PAGADO con 2 ítems distintos:
    # Producto 1 (qty 2, precio 14500, costo congelado 7681.99) + Producto 5 (qty 3, precio 3500, costo 2100.00)
    # total = 29000 + 10500 = 39500.00 | costo_hist = 15363.98 + 6300.00 = 21663.98
    venta = client.post(
        "/ventas",
        json={
            "clave_idempotencia": "TEST-REP-CARDINALIDAD-001",
            "cliente_ocasional_nombre": "Cliente Reporte",
            "estado_pedido": "ENTREGADO",
            "estado_pago": "PAGADO",
            "medio_pago": "EFECTIVO",
            "items": [
                {"producto_id": 1, "cantidad": "2.0000"},
                {"producto_id": 5, "cantidad": "3.0000"},
            ],
        },
    )
    assert venta.status_code == 201
    venta_id = venta.json()["id"]

    # 2 notas de crédito sobre la MISMA venta: 1000 + 2500 = 3500.00
    assert (
        client.post(
            "/notas-credito",
            json={"venta_id": venta_id, "monto": "1000.00", "motivo": "Ajuste 1"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/notas-credito",
            json={"venta_id": venta_id, "monto": "2500.00", "motivo": "Ajuste 2"},
        ).status_code
        == 201
    )

    # 1 compra hoy por $5.000
    assert (
        client.post(
            "/compras",
            json={
                "fecha": hoy,
                "descripcion": "Compra test reporte",
                "monto_total": "5000.00",
                "medio_pago": "EFECTIVO",
            },
        ).status_code
        == 201
    )

    despues = client.get(f"/reportes/resumen?desde={hoy}&hasta={hoy}").json()

    assert despues["cantidad_ventas"] - base["cantidad_ventas"] == 1
    assert Decimal(despues["ventas_brutas"]) - Decimal(base["ventas_brutas"]) == Decimal(
        "39500.00"
    )
    assert Decimal(despues["total_notas_credito"]) - Decimal(
        base["total_notas_credito"]
    ) == Decimal("3500.00")
    assert Decimal(despues["ventas_cobradas_netas"]) - Decimal(
        base["ventas_cobradas_netas"]
    ) == Decimal("36000.00")
    assert Decimal(despues["saldo_pendiente_cobro"]) - Decimal(
        base["saldo_pendiente_cobro"]
    ) == Decimal("0.00")
    assert Decimal(despues["costo_historico_vendido"]) - Decimal(
        base["costo_historico_vendido"]
    ) == Decimal("21663.98")
    assert Decimal(despues["total_compras"]) - Decimal(base["total_compras"]) == Decimal(
        "5000.00"
    )
    assert Decimal(despues["ganancia_bruta_historica"]) - Decimal(
        base["ganancia_bruta_historica"]
    ) == Decimal("14336.02")
    assert Decimal(despues["ganancia_neta_estimada"]) - Decimal(
        base["ganancia_neta_estimada"]
    ) == Decimal("31000.00")

    # Subir el precio de Carne Picada después NO altera el costo histórico reportado
    assert (
        client.patch("/insumos/1", json={"costo_reposicion": "15000.00"}).status_code
        == 200
    )
    tras_aumento = client.get(f"/reportes/resumen?desde={hoy}&hasta={hoy}").json()
    assert Decimal(tras_aumento["costo_historico_vendido"]) == Decimal(
        despues["costo_historico_vendido"]
    )


def test_ranking_productos_por_margen_y_volumen_cuadratura_exacta(
    client: TestClient, db_session: Session
) -> None:
    """GET /reportes/ranking ordena por margen y volumen excluyendo ventas CANCELADAS."""
    desde, hasta = _rango_completo_seed(db_session)
    resp_margen = client.get(
        f"/reportes/ranking?desde={desde.isoformat()}&hasta={hasta.isoformat()}&ordenar_por=margen"
    )
    assert resp_margen.status_code == 200
    body_margen = resp_margen.json()
    assert body_margen["ordenar_por"] == "margen"
    productos = body_margen["productos"]
    assert len(productos) == 2

    # 30 ventas semilla, venta 30 está CANCELADO -> 29 empanadas y 14 coca-colas
    assert productos[0]["sku"] == "EMP-CAR-12"
    assert Decimal(productos[0]["unidades_vendidas"]) == Decimal("29.0000")
    assert productos[1]["sku"] == "BEB-COC-15"
    assert Decimal(productos[1]["unidades_vendidas"]) == Decimal("14.0000")

    for prod in productos:
        ingresos = Decimal(prod["ingresos_brutos"])
        costo = Decimal(prod["costo_historico"])
        margen = Decimal(prod["margen_total"])
        assert margen == ingresos - costo
        assert Decimal(prod["margen_pct"]) == (
            (margen / ingresos) * Decimal("100")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    # Validar diferencia entre ordenar_por=volumen vs ordenar_por=margen con venta hoy
    hoy = datetime.now(UTC).date().isoformat()
    assert (
        client.post(
            "/ventas",
            json={
                "clave_idempotencia": "TEST-RANK-VOL-001",
                "estado_pedido": "ENTREGADO",
                "estado_pago": "PAGADO",
                "medio_pago": "EFECTIVO",
                "items": [
                    {"producto_id": 1, "cantidad": "1.0000"},  # mayor margen, qty 1
                    {"producto_id": 6, "cantidad": "5.0000"},  # mayor volumen, qty 5
                ],
            },
        ).status_code
        == 201
    )

    top_margen_hoy = client.get(
        f"/reportes/ranking?desde={hoy}&hasta={hoy}&ordenar_por=margen"
    ).json()["productos"]
    top_volumen_hoy = client.get(
        f"/reportes/ranking?desde={hoy}&hasta={hoy}&ordenar_por=volumen"
    ).json()["productos"]

    assert top_margen_hoy[0]["producto_id"] == 1
    assert top_volumen_hoy[0]["producto_id"] == 6
    assert Decimal(top_volumen_hoy[0]["unidades_vendidas"]) == Decimal("5.0000")


def test_reportes_validacion_fechas_y_decimal_estricto(client: TestClient) -> None:
    """desde > hasta responde 422 MD-CORE-001 y todos los importes usan Decimal sin float."""
    for ruta in ("/reportes/resumen", "/reportes/ranking"):
        resp = client.get(f"{ruta}?desde=2026-12-31&hasta=2026-01-01")
        assert resp.status_code == 422
        assert resp.json()["error"]["codigo"] == "MD-CORE-001"

    campos_resumen = (
        "ventas_brutas",
        "total_notas_credito",
        "ventas_cobradas_netas",
        "saldo_pendiente_cobro",
        "costo_historico_vendido",
        "total_compras",
        "ganancia_bruta_historica",
        "ganancia_neta_estimada",
    )
    for campo in campos_resumen:
        anotacion = ResumenFinancieroResponse.model_fields[campo].annotation
        tipos = get_args(anotacion) or (anotacion,)
        assert Decimal in tipos and float not in tipos

    campos_ranking = (
        "unidades_vendidas",
        "ingresos_brutos",
        "costo_historico",
        "margen_total",
        "margen_pct",
    )
    for campo in campos_ranking:
        anotacion = ProductoRankingItemResponse.model_fields[campo].annotation
        tipos = get_args(anotacion) or (anotacion,)
        assert Decimal in tipos and float not in tipos
