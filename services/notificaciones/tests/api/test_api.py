from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"


def test_health_cumple_estandar_del_chasis(cliente: TestClient) -> None:
    r = cliente.get("/health")

    assert r.status_code == 200
    assert r.json() == {
        "status": "UP",
        "service": "notificaciones",
        "version": "0.1.0",
        "node": "sur",
    }


def test_ready_responde(cliente: TestClient) -> None:
    assert cliente.get("/ready").status_code == 200


def test_propaga_trace_id_recibido(cliente: TestClient) -> None:
    r = cliente.get(
        "/health",
        headers={"traceparent": f"00-{TRACE}-00f067aa0ba902b7-01"},
    )

    assert r.headers["traceparent"].startswith(f"00-{TRACE}-")


def test_genera_trace_id_si_no_llega(cliente: TestClient) -> None:
    r = cliente.get("/health")

    assert len(r.headers["traceparent"].split("-")[1]) == 32


def test_crear_campana_responde_no_implementado(
    cliente: TestClient, cuerpo_fresas: dict
) -> None:
    r = cliente.post(
        "/api/v1/campanas",
        json=cuerpo_fresas,
        headers={"traceparent": f"00-{TRACE}-00f067aa0ba902b7-01"},
    )

    assert r.status_code == 501
    assert r.headers["content-type"].startswith("application/problem+json")
    cuerpo = r.json()
    assert cuerpo["status"] == 501
    assert cuerpo["trace_id"] == TRACE


def test_obtener_campana_responde_no_implementado(cliente: TestClient) -> None:
    r = cliente.get(f"/api/v1/campanas/{uuid4()}")

    assert r.status_code == 501
    assert r.headers["content-type"].startswith("application/problem+json")


def test_cuerpo_invalido_devuelve_problem_details(cliente: TestClient) -> None:
    r = cliente.post("/api/v1/campanas", json={"nombre": ""})

    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["title"] == "Solicitud inválida"
