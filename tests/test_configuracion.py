import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.configuracion import ConfiguracionMarca


def test_obtener_configuracion_marca_seed_id_1(client: TestClient) -> None:
    """GET /configuracion/marca retorna la fila única id=1 sembrada en db/02_seed.sql."""
    resp = client.get("/configuracion/marca")
    assert resp.status_code == 200
    data = resp.json()

    assert data["id"] == 1
    assert data["nombre_negocio"] == "May Delicias"
    assert data["logo_url"] == "/assets/logo-may-delicias.png"
    assert data["horarios"]["lunes"] == {"abierto": False}
    assert data["horarios"]["viernes"] == {
        "abierto": True,
        "apertura": "10:00",
        "cierre": "22:30",
    }


def test_actualizar_marca_y_horarios_siempre_sobre_id_1(
    client: TestClient, db_session: Session
) -> None:
    """PATCH /configuracion/marca actualiza parcialmente el registro único id=1."""
    nuevos_horarios = {
        "lunes": {"abierto": False},
        "martes": {"abierto": True, "apertura": "09:30", "cierre": "14:30"},
        "miercoles": {"abierto": True, "apertura": "10:00", "cierre": "22:00"},
        "jueves": {"abierto": True, "apertura": "10:00", "cierre": "22:00"},
        "viernes": {"abierto": True, "apertura": "10:00", "cierre": "23:00"},
        "sabado": {"abierto": True, "apertura": "10:00", "cierre": "23:00"},
        "domingo": {"abierto": True, "apertura": "10:30", "cierre": "15:00"},
    }
    resp = client.patch(
        "/configuracion/marca",
        json={
            "nombre_negocio": "  May Delicias Rotisería  ",
            "logo_url": "https://cdn.maydelicias.com/logo.png",
            "horarios": nuevos_horarios,
        },
    )
    assert resp.status_code == 200
    act = resp.json()

    assert act["id"] == 1
    assert act["nombre_negocio"] == "May Delicias Rotisería"
    assert act["logo_url"] == "https://cdn.maydelicias.com/logo.png"
    assert act["horarios"]["martes"] == {
        "abierto": True,
        "apertura": "09:30",
        "cierre": "14:30",
    }
    assert act["horarios"]["lunes"] == {"abierto": False}

    # Siempre existe exactamente 1 fila (id=1) en configuracion_marca
    assert db_session.scalar(select(func.count(ConfiguracionMarca.id))) == 1


def test_horarios_invalidos_retornan_422_md_conf_002(client: TestClient) -> None:
    """apertura >= cierre, formato inválido, día inexistente o horarios null -> 422 MD-CONF-002."""
    casos_invalidos = [
        {"horarios": {"martes": {"abierto": True, "apertura": "22:00", "cierre": "10:00"}}},
        {"horarios": {"martes": {"abierto": True, "apertura": "10:00", "cierre": "10:00"}}},
        {"horarios": {"martes": {"abierto": True, "apertura": "10:00"}}},
        {"horarios": {"martes": {"abierto": True, "apertura": "25:99", "cierre": "23:00"}}},
        {"horarios": {"osvaldo": {"abierto": True, "apertura": "10:00", "cierre": "20:00"}}},
        {"horarios": None},
    ]
    for payload in casos_invalidos:
        resp = client.patch("/configuracion/marca", json=payload)
        assert resp.status_code == 422
        body = resp.json()
        assert body["error"]["codigo"] == "MD-CONF-002"
        assert (
            body["error"]["mensaje"]
            == "El formato de horarios de apertura y cierre no es válido."
        )


def test_restriccion_registro_unico_impide_id_distinto_de_1(
    client: TestClient, db_session: Session
) -> None:
    """Ni la API ni PostgreSQL permiten insertar/operar registros con id != 1 ni URLs inseguras."""
    # Enviar id=2 en PATCH rechazado por extra="forbid"
    assert (
        client.patch(
            "/configuracion/marca", json={"id": 2, "nombre_negocio": "Otra"}
        ).status_code
        == 422
    )

    # POST y DELETE no existen sobre /configuracion/marca
    assert client.post("/configuracion/marca", json={"nombre_negocio": "Otra"}).status_code == 405
    assert client.delete("/configuracion/marca").status_code == 405

    # Esquema inseguro en logo_url rechazado (422)
    assert (
        client.patch(
            "/configuracion/marca", json={"logo_url": "javascript:alert(1)"}
        ).status_code
        == 422
    )

    # A nivel PostgreSQL CHECK (id = 1) impide insertar id=2
    with pytest.raises(IntegrityError):
        db_session.add(
            ConfiguracionMarca(id=2, nombre_negocio="Duplicada", horarios={})
        )
        db_session.flush()
    db_session.rollback()
