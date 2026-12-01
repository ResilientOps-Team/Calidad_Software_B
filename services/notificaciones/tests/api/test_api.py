from __future__ import annotations

from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from application.casos_uso import COLA_ENVIOS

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


def test_crear_campana_encola_un_mensaje_por_destinatario(
    cliente: TestClient, cuerpo_fresas: dict, app_deps
) -> None:
    r = cliente.post(
        "/api/v1/campanas",
        json=cuerpo_fresas,
        headers={"traceparent": f"00-{TRACE}-00f067aa0ba902b7-01"},
    )

    assert r.status_code == 201
    cuerpo = r.json()
    assert cuerpo["estado"] == "en_cola"
    assert cuerpo["total"] == 100
    assert cuerpo["enviados"] == 0
    assert cuerpo["trace_id"] == TRACE
    assert app_deps["cola"].profundidad(COLA_ENVIOS) == 100


def test_obtener_campana_devuelve_avance_y_throughput(
    cliente: TestClient, cuerpo_fresas: dict
) -> None:
    creada = cliente.post(
        "/api/v1/campanas",
        json=cuerpo_fresas,
        headers={"traceparent": f"00-{TRACE}-00f067aa0ba902b7-01"},
    )
    assert creada.status_code == 201
    campana_id = creada.json()["id"]

    r = cliente.get(f"/api/v1/campanas/{campana_id}")

    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["id"] == campana_id
    assert cuerpo["estado"] == "en_cola"
    assert cuerpo["total"] == 100
    assert cuerpo["enviados"] == 0
    assert cuerpo["fallidos"] == 0
    assert cuerpo["mensajes_por_segundo"] == 0.0
    assert cuerpo["trace_id"] == TRACE


def test_obtener_campana_inexistente_devuelve_404(cliente: TestClient) -> None:
    r = cliente.get(f"/api/v1/campanas/{uuid4()}")

    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["title"] == "Campaña no encontrada"


def test_cuerpo_invalido_devuelve_problem_details(cliente: TestClient) -> None:
    r = cliente.post("/api/v1/campanas", json={"nombre": ""})

    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["title"] == "Solicitud inválida"


def test_sin_productores_devuelve_campana_invalida(cliente: TestClient) -> None:
    r = cliente.post(
        "/api/v1/campanas",
        json={
            "nombre": "Vacia",
            "plantilla": "hola",
            "criterios": {"cultivo": "fresa", "regiones": ["TUMBES"]},
        },
    )

    assert r.status_code == 422
    assert r.json()["title"] == "Campaña inválida"


def test_padron_caido_deja_la_campana_en_espera_sin_500(
    cuerpo_fresas: dict, app_deps
) -> None:
    from fastapi.testclient import TestClient

    from domain.errores import PadronNoDisponible
    from main import crear_app

    class PadronCaido:
        def listar_productores(self, **_: object) -> list:
            raise PadronNoDisponible("padrón sin respuesta")

        def contar_productores(self, _: object) -> int:
            raise PadronNoDisponible("padrón sin respuesta")

    cliente = TestClient(
        crear_app(
            padron=PadronCaido(),  # type: ignore[arg-type]
            cola=app_deps["cola"],
            repositorio=app_deps["repositorio"],
        )
    )

    r = cliente.post("/api/v1/campanas", json=cuerpo_fresas)

    assert r.status_code == 201
    assert r.json()["estado"] == "en_espera"
    assert app_deps["cola"].profundidad(COLA_ENVIOS) == 0
    guardada = app_deps["repositorio"].obtener(UUID(r.json()["id"]))
    assert guardada.estado.value == "en_espera"
