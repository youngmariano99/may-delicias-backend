from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.insumo import Insumo
from app.models.staging import StagingPrecioProveedor


def test_resumen_staging_seed_separa_validas_y_observadas_con_trim(
    client: TestClient,
) -> None:
    """Los 4 registros sembrados en seed devuelven 3 válidas normalizadas con TRIM y 1 observada."""
    response = client.get("/insumos/staging")
    assert response.status_code == 200

    data = response.json()
    assert data["total_filas"] == 4
    assert data["total_validas"] == 3
    assert data["total_observadas"] == 1

    validas_por_ext = {f["external_id_limpio"]: f for f in data["filas_validas"]}
    assert validas_por_ext["PROV-CAR-01"]["external_id_raw"] == "  PROV-CAR-01 "
    assert Decimal(validas_por_ext["PROV-CAR-01"]["precio_decimal"]) == Decimal(
        "10200.00"
    )
    assert (
        validas_por_ext["PROV-MAY-01"]["nombre_raw"] == "  Tapas de Empanada (x12)  "
    )
    assert validas_por_ext["PROV-MAY-01"]["nombre_limpio"] == "Tapas de Empanada (x12)"
    assert Decimal(validas_por_ext["PROV-MAY-01"]["precio_decimal"]) == Decimal(
        "1600.50"
    )
    assert "PROV-MAY-99" in validas_por_ext

    observada = data["filas_observadas"][0]
    assert observada["external_id_limpio"] == "PROV-VER-01"
    assert observada["precio_raw"] == "PRECIO_INVALIDO"
    assert observada["precio_decimal"] is None
    assert observada["es_valida"] is False
    assert len(observada["errores"]) >= 1


def test_ingestar_lote_con_espacios_y_precio_invalido_guarda_raw_y_retorna_resumen(
    client: TestClient, db_session: Session
) -> None:
    """POST /insumos/staging guarda filas intactas en VARCHAR y retorna válidas y observadas."""
    payload = {
        "filas": [
            {
                "external_id_raw": "  PROV-TEST-01  ",
                "nombre_raw": "   Harina 0000 Premium   ",
                "precio_raw": " 1450.75 ",
                "proveedor_raw": "  Molino del Sur  ",
            },
            {
                "external_id_raw": "PROV-TEST-02",
                "nombre_raw": "Sal Fina",
                "precio_raw": "NO_ES_NUMERO",
                "proveedor_raw": "Distribuidora Pringles Mayorista",
            },
        ]
    }
    response = client.post("/insumos/staging", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert data["total_filas"] == 2
    assert data["total_validas"] == 1
    assert data["total_observadas"] == 1

    valida = data["filas_validas"][0]
    assert valida["external_id_raw"] == "  PROV-TEST-01  "
    assert valida["external_id_limpio"] == "PROV-TEST-01"
    assert valida["nombre_raw"] == "   Harina 0000 Premium   "
    assert valida["nombre_limpio"] == "Harina 0000 Premium"
    assert valida["proveedor_limpio"] == "Molino del Sur"
    assert Decimal(valida["precio_decimal"]) == Decimal("1450.75")
    assert valida["es_valida"] is True

    observada = data["filas_observadas"][0]
    assert observada["external_id_limpio"] == "PROV-TEST-02"
    assert observada["precio_raw"] == "NO_ES_NUMERO"
    assert observada["precio_decimal"] is None
    assert observada["es_valida"] is False

    # Confirmar persistencia cruda VARCHAR en PostgreSQL
    fila_bd = db_session.scalar(
        select(StagingPrecioProveedor).where(StagingPrecioProveedor.id == valida["id"])
    )
    assert fila_bd is not None
    assert fila_bd.external_id_raw == "  PROV-TEST-01  "
    assert fila_bd.nombre_raw == "   Harina 0000 Premium   "
    assert fila_bd.precio_raw == " 1450.75 "


def test_validar_lote_con_errores_retorna_400_md_insu_004_sin_modificar_insumos(
    client: TestClient, db_session: Session
) -> None:
    """POST /insumos/staging/validar alerta 400 MD-INSU-004 y no modifica insumos."""
    insumos_antes = [
        (i.id, i.external_id, i.costo_reposicion)
        for i in db_session.scalars(select(Insumo).order_by(Insumo.id.asc())).all()
    ]

    response = client.post("/insumos/staging/validar")
    assert response.status_code == 400

    body = response.json()
    assert body["error"]["codigo"] == "MD-INSU-004"
    assert (
        body["error"]["mensaje"]
        == "Se detectaron filas con precios inválidos en el archivo importado."
    )

    db_session.expire_all()
    insumos_despues = [
        (i.id, i.external_id, i.costo_reposicion)
        for i in db_session.scalars(select(Insumo).order_by(Insumo.id.asc())).all()
    ]
    assert insumos_despues == insumos_antes


def test_validar_lote_sin_errores_retorna_200_con_decimal(
    client: TestClient, db_session: Session
) -> None:
    """Un lote sin filas observadas pasa POST /insumos/staging/validar con HTTP 200."""
    db_session.execute(
        delete(StagingPrecioProveedor).where(
            StagingPrecioProveedor.precio_raw == "PRECIO_INVALIDO"
        )
    )
    db_session.flush()

    response = client.post("/insumos/staging/validar")
    assert response.status_code == 200

    data = response.json()
    assert data["total_filas"] == 3
    assert data["total_validas"] == 3
    assert data["total_observadas"] == 0
    for fila in data["filas_validas"]:
        assert Decimal(fila["precio_decimal"]) >= Decimal("0.00")


def test_validador_rechaza_espacios_vacios_negativos_nan_y_mas_de_dos_decimales(
    client: TestClient,
) -> None:
    """Cadenas vacías tras TRIM, negativos, NaN/Infinity y >2 decimales quedan observados."""
    payload = {
        "filas": [
            {
                "external_id_raw": "   ",
                "nombre_raw": "   ",
                "precio_raw": "-10.00",
                "proveedor_raw": None,
            },
            {
                "external_id_raw": "PROV-NAN",
                "nombre_raw": "Insumo NaN",
                "precio_raw": "NaN",
                "proveedor_raw": "Test",
            },
            {
                "external_id_raw": "PROV-DEC3",
                "nombre_raw": "Insumo 3 Decimales",
                "precio_raw": "120.555",
                "proveedor_raw": "Test",
            },
        ]
    }
    response = client.post("/insumos/staging", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert data["total_validas"] == 0
    assert data["total_observadas"] == 3
    assert len(data["filas_observadas"][0]["errores"]) == 3
    assert data["filas_observadas"][1]["precio_decimal"] is None
    assert data["filas_observadas"][2]["precio_decimal"] is None
