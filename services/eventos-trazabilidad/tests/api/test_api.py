from __future__ import annotations

from uuid import UUID, uuid4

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


def test_ready_responde_503_si_la_base_no_esta_disponible(cliente_sin_base: TestClient) -> None:
    r = cliente_sin_base.get("/ready", headers={"traceparent": f"00-{TRACE}-00f067aa0ba902b7-01"})

    assert r.status_code == 503
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["trace_id"] == TRACE


def test_ready_responde_503_si_el_broker_no_esta_disponible(
    cliente_sin_broker: TestClient,
) -> None:
    r = cliente_sin_broker.get("/ready")

    assert r.status_code == 503
    assert "broker" in r.json()["detail"]


def test_registrar_un_evento_publica_evento_registrado_con_su_trace_id(
    cliente: TestClient, cuerpo_aspirina: dict
) -> None:
    traceparent = f"00-{TRACE}-00f067aa0ba902b7-01"

    creado = cliente.post(
        "/api/v1/eventos", json=cuerpo_aspirina, headers={"traceparent": traceparent}
    )

    publicados = cliente.app.state.publicador.publicados
    assert [e.id for e in publicados] == [UUID(creado.json()["id"])]
    assert publicados[0].trace_id == TRACE


def test_health_sigue_en_200_aunque_la_base_no_este_disponible(
    cliente_sin_base: TestClient,
) -> None:
    # /health es liveness: reiniciar el proceso no arregla la base.
    assert cliente_sin_base.get("/health").status_code == 200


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
    assert len(derivados) >= 20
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


def _registrar(cliente: TestClient, cuerpo: dict, lat: float, lon: float, ts: str) -> None:
    r = cliente.post("/api/v1/eventos", json={**cuerpo, "lat": lat, "lon": lon, "timestamp": ts})
    assert r.status_code == 201


def test_indicadores_por_region_y_provincia(cliente: TestClient, cuerpo_aspirina: dict) -> None:
    _registrar(cliente, cuerpo_aspirina, -15.8402, -70.0219, "2026-11-30T09:15:00-05:00")  # Puno
    _registrar(cliente, cuerpo_aspirina, -15.4997, -70.1333, "2026-11-30T15:00:00-05:00")  # Juliaca
    _registrar(cliente, cuerpo_aspirina, -12.0464, -77.0428, "2026-10-01T10:00:00-05:00")  # Lima

    region = cliente.get("/api/v1/indicadores", params={"nivel": "region"}).json()
    provincia = cliente.get("/api/v1/indicadores", params={"nivel": "provincia"}).json()

    assert region["nivel"] == "region"
    assert [(i["nombre"], i["total_eventos"]) for i in region["indicadores"]] == [
        ("PUNO", 2),
        ("LIMA", 1),
    ]
    assert region["indicadores"][0]["por_turno"] == {"manana": 1, "tarde": 1}
    assert len(provincia["indicadores"]) == 3


def test_indicadores_filtrados_desde_una_fecha(cliente: TestClient, cuerpo_aspirina: dict) -> None:
    _registrar(cliente, cuerpo_aspirina, -15.8402, -70.0219, "2026-11-30T09:15:00-05:00")
    _registrar(cliente, cuerpo_aspirina, -12.0464, -77.0428, "2026-10-01T10:00:00-05:00")

    r = cliente.get("/api/v1/indicadores", params={"nivel": "region", "desde": "2026-11-01"})

    assert r.json()["desde"] == "2026-11-01"
    assert [i["nombre"] for i in r.json()["indicadores"]] == ["PUNO"]


def test_indicadores_por_defecto_agrupa_por_region(cliente: TestClient) -> None:
    r = cliente.get("/api/v1/indicadores")

    assert r.status_code == 200
    assert r.json() == {"nivel": "region", "desde": None, "indicadores": []}


def test_indicadores_con_nivel_invalido_devuelve_problem_details(cliente: TestClient) -> None:
    r = cliente.get("/api/v1/indicadores", params={"nivel": "pais"})

    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")
