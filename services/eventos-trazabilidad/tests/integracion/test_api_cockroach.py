"""EVT-09: la API completa sobre CockroachDB; lo registrado sigue ahí tras reiniciar."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from infrastructure.config import Config
from main import crear_app


@pytest.fixture
def config(url_migrada: str) -> Iterator[Config]:
    motor = create_engine(url_migrada)
    try:
        with motor.begin() as conexion:
            conexion.execute(text("TRUNCATE eventos"))
    finally:
        motor.dispose()
    yield Config(
        service_name="eventos-trazabilidad",
        version="0.1.0",
        nodo="sur",
        repositorio="cockroach",
        db_url=url_migrada,
    )


def _cliente(config: Config) -> TestClient:
    return TestClient(crear_app(config=config))


def test_ready_comprueba_la_base(config: Config) -> None:
    assert _cliente(config).get("/ready").status_code == 200


def test_un_evento_registrado_se_consulta_despues_de_reiniciar(
    config: Config, cuerpo_aspirina: dict[str, object]
) -> None:
    creado = _cliente(config).post("/api/v1/eventos", json=cuerpo_aspirina)
    assert creado.status_code == 201

    reiniciado = _cliente(config)  # otra instancia de la app, mismo CockroachDB
    leido = reiniciado.get(f"/api/v1/eventos/{creado.json()['id']}")

    assert leido.status_code == 200
    assert leido.json() == creado.json()


def test_los_indicadores_cuentan_lo_guardado_en_la_base(
    config: Config, cuerpo_aspirina: dict[str, object]
) -> None:
    cliente = _cliente(config)
    for _ in range(3):
        assert cliente.post("/api/v1/eventos", json=cuerpo_aspirina).status_code == 201

    r = _cliente(config).get("/api/v1/indicadores", params={"nivel": "region"})

    assert r.status_code == 200
    puno = next(i for i in r.json()["indicadores"] if i["nombre"] == "PUNO")
    assert puno["total_eventos"] == 3
