import ast
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import get_args

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.insumo import Insumo
from app.models.producto import Producto
from app.schemas.insumo import (
    ImpactoPrecioInsumoResponse,
    ProductoAfectadoImpactoResponse,
)
from app.schemas.producto import ProductoResponse
from app.services.costeo_service import CosteoService, ItemRecetaCosteo


def test_ausencia_total_de_float_en_costeo_service_y_schemas() -> None:
    """Verifica por AST y anotaciones Pydantic que ningún cálculo de costeo utiliza float."""
    ruta_costeo = Path(__file__).resolve().parent.parent / "app" / "services" / "costeo_service.py"
    arbol = ast.parse(ruta_costeo.read_text(encoding="utf-8"))

    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Constant):
            assert not isinstance(
                nodo.value, float
            ), f"Literal float prohibido en costeo_service.py: {nodo.value!r}"
        if isinstance(nodo, ast.Name):
            assert nodo.id != "float", "Referencia a float prohibida en costeo_service.py"

    campos_por_schema = {
        ProductoResponse: ("precio_venta", "costo_unitario_manual", "rinde_unidades", "costo_vigente", "margen_pct"),
        ProductoAfectadoImpactoResponse: (
            "precio_venta",
            "costo_actual",
            "costo_proyectado",
            "diferencia_costo",
            "margen_actual_pct",
            "margen_proyectado_pct",
        ),
        ImpactoPrecioInsumoResponse: ("costo_actual", "nuevo_costo"),
    }
    for schema_cls, campos in campos_por_schema.items():
        for campo in campos:
            anotacion = schema_cls.model_fields[campo].annotation
            tipos = get_args(anotacion) or (anotacion,)
            assert Decimal in tipos, f"{schema_cls.__name__}.{campo} debe usar Decimal"
            assert float not in tipos, f"{schema_cls.__name__}.{campo} no puede usar float"


def test_formula_costo_insumo_ajustado_y_validacion_merma() -> None:
    """Valida fórmula exacta (cantidad / (1 - merma/100)) * costo y rechazo MD-PROD-006."""
    # Sin merma (0%)
    sin_merma = CosteoService.calcular_costo_insumo_ajustado(
        Decimal("4.0000"), Decimal("0.00"), Decimal("1450.00")
    )
    assert isinstance(sin_merma, Decimal)
    assert sin_merma == Decimal("5800.00")

    # Con merma 10%: (1.5 / 0.9) * 1200 = 2000 exactamente
    cebolla = CosteoService.calcular_costo_insumo_ajustado(
        Decimal("1.5000"), Decimal("10.00"), Decimal("1200.00")
    )
    assert cebolla == Decimal("2000")

    # Con merma 50%: (1 / 0.5) * 100 = 200
    mitad = CosteoService.calcular_costo_insumo_ajustado(
        Decimal("1"), Decimal("50"), Decimal("100")
    )
    assert mitad == Decimal("200")

    # Mermas inválidas (< 0 o >= 100) -> AppError MD-PROD-006 (422)
    for merma_invalida in (Decimal("-0.01"), Decimal("100"), Decimal("120")):
        with pytest.raises(AppError) as exc_info:
            CosteoService.calcular_costo_insumo_ajustado(
                Decimal("1"), merma_invalida, Decimal("100")
            )
        assert exc_info.value.codigo == "MD-PROD-006"
        assert exc_info.value.status_code == 422


def test_batch_costing_rinde_round_half_up_fallback_y_sin_division_por_cero() -> None:
    """Cubre rinde, ROUND_HALF_UP, fallback manual Nivel 1/sin rinde, margen y sin ZeroDivisionError."""
    # ROUND_HALF_UP exacto: 1.01 / 2 = 0.505 -> 0.51; 1.008 / 2 = 0.504 -> 0.50
    assert CosteoService.calcular_costo_vigente(
        rinde_unidades=Decimal("2"),
        costo_unitario_manual=Decimal("99.00"),
        items_receta=[
            ItemRecetaCosteo(Decimal("1"), Decimal("0"), Decimal("1.01")),
        ],
    ) == Decimal("0.51")

    assert CosteoService.calcular_costo_vigente(
        rinde_unidades=Decimal("2"),
        costo_unitario_manual=Decimal("99.00"),
        items_receta=[
            ItemRecetaCosteo(Decimal("1"), Decimal("0"), Decimal("1.008")),
        ],
    ) == Decimal("0.50")

    # Fallback a costo_unitario_manual en Nivel 1 (algún insumo sin cantidad_tanda)
    assert CosteoService.calcular_costo_vigente(
        rinde_unidades=Decimal("4"),
        costo_unitario_manual=Decimal("5200.555"),
        items_receta=[
            ItemRecetaCosteo(Decimal("2"), Decimal("10"), Decimal("1000")),
            ItemRecetaCosteo(None, Decimal("0"), Decimal("500")),
        ],
    ) == Decimal("5200.56")

    # Fallback sin división por cero cuando rinde_unidades es None o <= 0
    for rinde_invalido in (None, Decimal("0"), Decimal("-2")):
        assert CosteoService.calcular_costo_vigente(
            rinde_unidades=rinde_invalido,
            costo_unitario_manual=Decimal("3100.00"),
            items_receta=[
                ItemRecetaCosteo(Decimal("1"), Decimal("0"), Decimal("1000")),
            ],
        ) == Decimal("3100.00")

    # Sin receta y sin costo manual -> None
    assert (
        CosteoService.calcular_costo_vigente(
            rinde_unidades=Decimal("4"),
            costo_unitario_manual=None,
            items_receta=[],
        )
        is None
    )

    # Margen con precio_venta <= 0 o costo None -> None (sin ZeroDivisionError)
    assert CosteoService.calcular_margen_pct(Decimal("0.00"), Decimal("100.00")) is None
    assert CosteoService.calcular_margen_pct(Decimal("-50.00"), Decimal("10.00")) is None
    assert CosteoService.calcular_margen_pct(Decimal("1000.00"), None) is None
    assert CosteoService.calcular_margen_pct(Decimal("1000.00"), Decimal("400.00")) == Decimal("60.00")

    # CosteoService sin sesión BD (enriquecer lista vacía y producto sin receta)
    service_sin_db = CosteoService(db=None)
    assert service_sin_db.enriquecer_productos([]) == []
    ahora = datetime.now(UTC)
    prod_mem = Producto(
        id=999,
        sku="MEM-01",
        nombre="Producto Memoria",
        categoria_id=1,
        precio_venta=Decimal("2000.00"),
        costo_unitario_manual=Decimal("1000.00"),
        rinde_unidades=None,
        controla_stock=False,
        stock_actual=Decimal("0.0000"),
        creado_en=ahora,
        actualizado_en=ahora,
        eliminado_en=None,
    )
    enriquecido = service_sin_db.enriquecer_producto(prod_mem)
    assert enriquecido.costo_vigente == Decimal("1000.00")
    assert enriquecido.margen_pct == Decimal("50.00")
    lista_enriquecida = service_sin_db.enriquecer_productos([prod_mem])
    assert len(lista_enriquecida) == 1
    assert lista_enriquecida[0].costo_vigente == Decimal("1000.00")


def test_previsualizar_aumento_15_pct_carne_picada_no_persiste_y_coincide_al_centavo(
    client: TestClient, db_session: Session
) -> None:
    """Simula +15% en Carne Picada Especial (9500 -> 10925) y verifica cálculo exacto sin persistir."""
    carne = db_session.scalar(select(Insumo).where(Insumo.id == 1))
    assert carne is not None
    assert carne.costo_reposicion == Decimal("9500.00")

    nuevo_costo = (carne.costo_reposicion * Decimal("1.15")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    assert nuevo_costo == Decimal("10925.00")

    response = client.get(f"/insumos/1/productos-afectados?nuevo_costo={nuevo_costo}")
    assert response.status_code == 200
    body = response.json()

    assert body["insumo_id"] == 1
    assert body["insumo_nombre"] == "Carne Picada Especial"
    assert Decimal(body["costo_actual"]) == Decimal("9500.00")
    assert Decimal(body["nuevo_costo"]) == Decimal("10925.00")
    assert len(body["productos_afectados"]) == 1

    emp = body["productos_afectados"][0]
    assert emp["producto_id"] == 1
    assert emp["sku"] == "EMP-CAR-12"
    # Cálculo manual exacto al centavo:
    # Actual: ((2/0.85)*9500 + (1.5/0.90)*1200 + 4*1450 + 0.25*2300) / 4 = 7681.99
    # Proyectado (+15% carne=10925): ((2/0.85)*10925 + 2000 + 5800 + 575) / 4 = 8520.220588... -> 8520.22
    assert Decimal(emp["costo_actual"]) == Decimal("7681.99")
    assert Decimal(emp["costo_proyectado"]) == Decimal("8520.22")
    assert Decimal(emp["diferencia_costo"]) == Decimal("838.23")
    assert Decimal(emp["margen_actual_pct"]) == Decimal("47.02")
    # ((14500 - 8520.22) / 14500) * 100 = 41.239862... -> 41.24
    assert Decimal(emp["margen_proyectado_pct"]) == Decimal("41.24")

    # Confirmar que NO se persistió ningún cambio en BD
    db_session.expire_all()
    carne_despues = db_session.scalar(select(Insumo).where(Insumo.id == 1))
    assert carne_despues is not None
    assert carne_despues.costo_reposicion == Decimal("9500.00")


def test_previsualizar_insumo_compartido_en_nivel2_y_nivel1(client: TestClient) -> None:
    """Insumo 4 (Queso Muzzarella) afecta Producto 2 (Nivel 2) y mantiene fallback manual en Producto 4 (Nivel 1)."""
    response = client.get("/insumos/4/productos-afectados?nuevo_costo=12000.00")
    assert response.status_code == 200
    afectados = {item["producto_id"]: item for item in response.json()["productos_afectados"]}

    assert 2 in afectados
    assert 4 in afectados

    # Producto 2 (Empanadas J&Q, rinde 3):
    # Actual: (1/0.98*10200 + 0.8/0.98*11500 + 3*1450) / 3 = 8048.64
    # Proyectado (muzzarella=12000): (1/0.98*12000 + 0.8/0.98*11500 + 4350) / 3 = 8660.884353... -> 8660.88
    emp_jyq = afectados[2]
    assert Decimal(emp_jyq["costo_actual"]) == Decimal("8048.64")
    assert Decimal(emp_jyq["costo_proyectado"]) == Decimal("8660.88")
    assert Decimal(emp_jyq["diferencia_costo"]) == Decimal("612.24")
    assert Decimal(emp_jyq["margen_actual_pct"]) == Decimal("42.51")
    # ((14000 - 8660.88) / 14000) * 100 = 38.136571... -> 38.14
    assert Decimal(emp_jyq["margen_proyectado_pct"]) == Decimal("38.14")

    # Producto 4 (Tarta J&Q, Nivel 1 sin cantidades): conserva fallback manual 5200.00
    tarta = afectados[4]
    assert Decimal(tarta["costo_actual"]) == Decimal("5200.00")
    assert Decimal(tarta["costo_proyectado"]) == Decimal("5200.00")
    assert Decimal(tarta["diferencia_costo"]) == Decimal("0.00")


def test_previsualizar_impacto_insumo_inexistente_y_costo_negativo(
    client: TestClient,
) -> None:
    """Insumo inexistente responde 404 MD-CORE-004 y nuevo_costo negativo responde 422 MD-INSU-003."""
    resp_404 = client.get("/insumos/999999/productos-afectados?nuevo_costo=5000.00")
    assert resp_404.status_code == 404
    assert resp_404.json()["error"]["codigo"] == "MD-CORE-004"

    resp_neg = client.get("/insumos/1/productos-afectados?nuevo_costo=-1.00")
    assert resp_neg.status_code == 422
    assert resp_neg.json()["error"]["codigo"] == "MD-INSU-003"
    assert (
        resp_neg.json()["error"]["mensaje"]
        == "El costo de reposición no puede ser negativo."
    )


def test_aumento_15_pct_carne_picada_recalcula_automaticamente_en_productos(
    client: TestClient,
) -> None:
    """Aplicar +15% en Carne Picada recalcula automáticamente GET /productos/1 y GET /productos."""
    resp_patch = client.patch("/insumos/1", json={"costo_reposicion": "10925.00"})
    assert resp_patch.status_code == 200

    emp_individual = client.get("/productos/1").json()
    assert Decimal(emp_individual["costo_vigente"]) == Decimal("8520.22")
    assert Decimal(emp_individual["margen_pct"]) == Decimal("41.24")

    listado = {p["id"]: p for p in client.get("/productos").json()}
    assert Decimal(listado[1]["costo_vigente"]) == Decimal("8520.22")
    assert Decimal(listado[1]["margen_pct"]) == Decimal("41.24")
