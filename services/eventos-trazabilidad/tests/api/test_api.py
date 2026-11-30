from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"


def test_health_cumple_estandar_del_chasis(cliente: TestClient) -> None:
    r = cliente.get("/health")

    assert r.status_code == 200
    assert r.json() == {
        "status": "UP",
        "service": "eventos-trazabilidad",
        "version": "0.1.0",
        "node": "sur",
    }


def test_ready_responde(cliente: TestClient) -> None:
    assert cliente.get("/ready").status_code == 200


def test_registrar_y_consultar_evento(cliente: TestClient, cuerpo_aspirina: dict) -> None:
    creado = cliente.post("/api/v1/eventos", json=cuerpo_aspirina)
    assert creado.status_code == 201
    evento = creado.json()
    assert evento["nodo"] == "sur"
    assert evento["entrada"]["medicamento"] == "aspirina 100 mg"
    assert "derivados" in evento

    consultado = cliente.get(f"/api/v1/eventos/{evento['id']}")
    assert consultado.status_code == 200
    assert consultado.json() == evento


def test_evento_aspirina_en_puno_vuelve_enriquecido(
    cliente: TestClient, cuerpo_aspirina: dict
) -> None:
    derivados = cliente.post("/api/v1/eventos", json=cuerpo_aspirina).json()["derivados"]

    assert derivados["ubigeo"] == "210101"
    assert derivados["region"] == "PUNO"
    assert derivados["macro_region"] == "sur"
    assert derivados["turno"] == "manana"
    assert derivados["semana_epidemiologica"] == 48
    assert derivados["colegio_profesional"] == "CMP"
    assert len(derivados) >= 20  # EVT-07: un evento de 7 campos devuelve ≥ 20 datos
    assert all(valor is not None for valor in derivados.values())


def test_propaga_trace_id_recibido(cliente: TestClient, cuerpo_aspirina: dict) -> None:
    r = cliente.post(
        "/api/v1/eventos",
        json=cuerpo_aspirina,
        headers={"traceparent": f"00-{TRACE}-00f067aa0ba902b7-01"},
    )

    assert r.json()["trace_id"] == TRACE
    assert r.headers["traceparent"].startswith(f"00-{TRACE}-")


def test_genera_trace_id_si_no_llega(cliente: TestClient) -> None:
    r = cliente.get("/health")

    assert len(r.headers["traceparent"].split("-")[1]) == 32


def test_evento_inexistente_devuelve_problem_details(cliente: TestClient) -> None:
    r = cliente.get(
        f"/api/v1/eventos/{uuid4()}", headers={"traceparent": f"00-{TRACE}-00f067aa0ba902b7-01"}
    )

    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/problem+json")
    cuerpo = r.json()
    assert cuerpo["status"] == 404
    assert cuerpo["trace_id"] == TRACE


def test_evento_con_coordenadas_invalidas_devuelve_422(
    cliente: TestClient, cuerpo_aspirina: dict
) -> None:
    r = cliente.post("/api/v1/eventos", json={**cuerpo_aspirina, "lat": 120})

    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")
    assert any(e["campo"].endswith("lat") for e in r.json()["errors"])


def test_evento_con_campo_desconocido_se_rechaza(
    cliente: TestClient, cuerpo_aspirina: dict
) -> None:
    r = cliente.post("/api/v1/eventos", json={**cuerpo_aspirina, "extra": 1})

    assert r.status_code == 422
