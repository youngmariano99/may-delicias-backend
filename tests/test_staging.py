from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.insumo import HistorialPrecioInsumo, Insumo
from app.models.staging import StagingPrecioProveedor
from app.repositories.staging_repository import StagingRepository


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


def test_procesar_lote_con_errores_rechaza_400_md_insu_004_sin_modificar_bd(
    client: TestClient, db_session: Session
) -> None:
    """POST /insumos/staging/procesar con fila inválida rechaza 400 MD-INSU-004 sin tocar BD."""
    total_insumos_antes = db_session.scalar(select(func.count(Insumo.id)))
    total_historial_antes = db_session.scalar(
        select(func.count(HistorialPrecioInsumo.id))
    )
    total_staging_antes = db_session.scalar(
        select(func.count(StagingPrecioProveedor.id))
    )

    response = client.post("/insumos/staging/procesar")
    assert response.status_code == 400
    assert response.json()["error"]["codigo"] == "MD-INSU-004"

    db_session.expire_all()
    assert db_session.scalar(select(func.count(Insumo.id))) == total_insumos_antes
    assert (
        db_session.scalar(select(func.count(HistorialPrecioInsumo.id)))
        == total_historial_antes
    )
    assert (
        db_session.scalar(select(func.count(StagingPrecioProveedor.id)))
        == total_staging_antes
    )


def test_procesar_upsert_crea_nuevos_actualiza_existentes_registra_historial_y_limpia_staging(
    client: TestClient, db_session: Session
) -> None:
    """Lote limpio (2 existentes + 1 nuevo) hace UPSERT ACID, registra historial y limpia staging."""
    db_session.execute(
        delete(StagingPrecioProveedor).where(
            StagingPrecioProveedor.precio_raw == "PRECIO_INVALIDO"
        )
    )
    db_session.flush()

    historial_antes = db_session.scalar(select(func.count(HistorialPrecioInsumo.id)))
    assert historial_antes is not None

    response = client.post("/insumos/staging/procesar")
    assert response.status_code == 200

    data = response.json()
    assert data["total_procesadas"] == 3
    assert data["creados"] == 1
    assert data["actualizados"] == 2
    assert data["sin_cambios"] == 0
    assert data["historial_registrado"] == 3
    assert data["filas_staging_limpiadas"] == 3

    por_ext = {item["external_id"]: item for item in data["detalle"]}
    assert por_ext["PROV-CAR-01"]["accion"] == "ACTUALIZADO"
    assert Decimal(por_ext["PROV-CAR-01"]["costo_anterior"]) == Decimal("9500.00")
    assert Decimal(por_ext["PROV-CAR-01"]["costo_nuevo"]) == Decimal("10200.00")

    assert por_ext["PROV-MAY-01"]["accion"] == "ACTUALIZADO"
    assert por_ext["PROV-MAY-01"]["nombre"] == "Tapas de Empanada (x12)"
    assert Decimal(por_ext["PROV-MAY-01"]["costo_nuevo"]) == Decimal("1600.50")

    assert por_ext["PROV-MAY-99"]["accion"] == "CREADO"
    assert por_ext["PROV-MAY-99"]["costo_anterior"] is None
    assert Decimal(por_ext["PROV-MAY-99"]["costo_nuevo"]) == Decimal("8900.00")
    assert por_ext["PROV-MAY-99"]["proveedor_id"] == 2

    db_session.expire_all()
    carne = db_session.scalar(select(Insumo).where(Insumo.external_id == "PROV-CAR-01"))
    assert carne is not None
    assert carne.costo_reposicion == Decimal("10200.00")
    assert carne.unidad_medida == "kg"

    queso_nuevo = db_session.scalar(
        select(Insumo).where(Insumo.external_id == "PROV-MAY-99")
    )
    assert queso_nuevo is not None
    assert queso_nuevo.costo_reposicion == Decimal("8900.00")
    assert queso_nuevo.proveedor_habitual_id == 2
    assert queso_nuevo.unidad_medida == "unidad"

    assert (
        db_session.scalar(select(func.count(HistorialPrecioInsumo.id)))
        == historial_antes + 3
    )
    assert db_session.scalar(select(func.count(StagingPrecioProveedor.id))) == 0


def test_procesar_upsert_es_idempotente_al_re_ejecutar_mismo_lote(
    client: TestClient, db_session: Session
) -> None:
    """Ejecutar dos veces el mismo lote de 3 registros no duplica insumos ni historial."""
    db_session.execute(delete(StagingPrecioProveedor))
    db_session.flush()

    lote_limpio = {
        "filas": [
            {
                "external_id_raw": "  PROV-CAR-01 ",
                "nombre_raw": "Carne Picada Especial",
                "precio_raw": "10500.00",
                "proveedor_raw": "Carnicería El Gaucho",
            },
            {
                "external_id_raw": "PROV-MAY-01",
                "nombre_raw": "  Tapas de Empanada (x12)  ",
                "precio_raw": "1700.00",
                "proveedor_raw": "Distribuidora Pringles Mayorista",
            },
            {
                "external_id_raw": "PROV-IDEM-01",
                "nombre_raw": "Levadura Seca 500g",
                "precio_raw": "3200.50",
                "proveedor_raw": "Distribuidora Pringles Mayorista",
            },
        ]
    }

    # Primera ejecución: actualiza 2 existentes + crea 1 nuevo
    resp_ingesta_1 = client.post("/insumos/staging", json=lote_limpio)
    assert resp_ingesta_1.status_code == 201
    resp_proc_1 = client.post("/insumos/staging/procesar")
    assert resp_proc_1.status_code == 200
    body_1 = resp_proc_1.json()
    assert body_1["creados"] == 1
    assert body_1["actualizados"] == 2
    assert body_1["historial_registrado"] == 3
    assert body_1["filas_staging_limpiadas"] == 3

    db_session.expire_all()
    total_insumos_tras_1 = db_session.scalar(select(func.count(Insumo.id)))
    total_historial_tras_1 = db_session.scalar(
        select(func.count(HistorialPrecioInsumo.id))
    )

    # Segunda ejecución del mismo lote exacto: idempotente (0 creados, 0 duplicados)
    resp_ingesta_2 = client.post("/insumos/staging", json=lote_limpio)
    assert resp_ingesta_2.status_code == 201
    resp_proc_2 = client.post("/insumos/staging/procesar")
    assert resp_proc_2.status_code == 200
    body_2 = resp_proc_2.json()
    assert body_2["total_procesadas"] == 3
    assert body_2["creados"] == 0
    assert body_2["actualizados"] == 0
    assert body_2["sin_cambios"] == 3
    assert body_2["historial_registrado"] == 0
    assert body_2["filas_staging_limpiadas"] == 3

    db_session.expire_all()
    assert db_session.scalar(select(func.count(Insumo.id))) == total_insumos_tras_1
    assert (
        db_session.scalar(select(func.count(HistorialPrecioInsumo.id)))
        == total_historial_tras_1
    )
    assert db_session.scalar(select(func.count(StagingPrecioProveedor.id))) == 0

    # Tercera ejecución con staging vacío: no-op seguro
    resp_proc_vacio = client.post("/insumos/staging/procesar")
    assert resp_proc_vacio.status_code == 200
    assert resp_proc_vacio.json()["total_procesadas"] == 0


def test_procesar_upsert_rollback_acid_ante_fallo_intermedio(
    client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Un fallo durante el procesamiento revierte todo (insumos, historial y staging)."""
    db_session.execute(
        delete(StagingPrecioProveedor).where(
            StagingPrecioProveedor.precio_raw == "PRECIO_INVALIDO"
        )
    )
    db_session.commit()

    carne_antes = db_session.scalar(
        select(Insumo.costo_reposicion).where(Insumo.external_id == "PROV-CAR-01")
    )
    total_insumos_antes = db_session.scalar(select(func.count(Insumo.id)))
    total_staging_antes = db_session.scalar(
        select(func.count(StagingPrecioProveedor.id))
    )

    def _fallar_historial(self: StagingRepository, registros: list) -> int:
        raise RuntimeError("Fallo simulado al registrar historial")

    monkeypatch.setattr(
        StagingRepository, "registrar_historial_precios", _fallar_historial
    )

    with TestClient(client.app, raise_server_exceptions=False) as safe_client:
        response = safe_client.post("/insumos/staging/procesar")
    assert response.status_code == 500
    assert response.json()["error"]["codigo"] == "MD-CORE-003"

    db_session.expire_all()
    assert (
        db_session.scalar(
            select(Insumo.costo_reposicion).where(Insumo.external_id == "PROV-CAR-01")
        )
        == carne_antes
    )
    assert db_session.scalar(select(func.count(Insumo.id))) == total_insumos_antes
    assert (
        db_session.scalar(select(func.count(StagingPrecioProveedor.id)))
        == total_staging_antes
    )
