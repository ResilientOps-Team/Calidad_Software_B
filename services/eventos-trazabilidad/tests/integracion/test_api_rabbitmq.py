"""EVT-10, criterio de aceptación: registrar un evento por la API deja `evento.registrado` en la
cola de RabbitMQ con el mismo `trace_id` que la petición."""

from __future__ import annotations

import json
from collections.abc import Callable

from fastapi.testclient import TestClient

from infrastructure.config import Config
from main import crear_app

TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"
LectorCola = Callable[[], list[tuple[object, bytes]]]


def _cliente(url: str) -> TestClient:
    config = Config(
        service_name="eventos-trazabilidad",
        version="0.1.0",
        nodo="sur",
        publicador="rabbitmq",
        rabbitmq_url=url,
    )
    return TestClient(crear_app(config=config))


def test_el_evento_registrado_llega_a_la_cola_con_el_trace_id_de_la_peticion(
    broker,
    leer_cola: LectorCola,
    cuerpo_aspirina: dict[str, object],
) -> None:
    traceparent = f"00-{TRACE}-00f067aa0ba902b7-01"

    creado = _cliente(broker.url).post(
        "/api/v1/eventos", json=cuerpo_aspirina, headers={"traceparent": traceparent}
    )

    assert creado.status_code == 201
    ((propiedades, cuerpo),) = leer_cola()
    version, trace_id, tramo, banderas = propiedades.headers["traceparent"].split("-")
    assert (version, trace_id, banderas) == ("00", TRACE, "01")
    assert tramo != "00f067aa0ba902b7", "la publicación es un tramo nuevo de la misma traza"
    mensaje = json.loads(cuerpo)
    assert mensaje["id"] == creado.json()["id"]
    assert mensaje["trace_id"] == TRACE
    assert mensaje["derivados"] == creado.json()["derivados"]


def test_ready_comprueba_el_broker(broker) -> None:
    assert _cliente(broker.url).get("/ready").status_code == 200
