from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from domain.evento import EventoEntrada, TipoEvento
from infrastructure.config import Config
from infrastructure.publicador_memoria import PublicadorEventosEnMemoria
from infrastructure.repositorio_memoria import RepositorioEventosEnMemoria
from main import crear_app

LIMA = timezone(timedelta(hours=-5))


class RepositorioSinBase(RepositorioEventosEnMemoria):
    """Simula que CockroachDB no responde."""

    def disponible(self) -> bool:
        return False


class PublicadorSinBroker(PublicadorEventosEnMemoria):
    """Simula que RabbitMQ no responde."""

    def disponible(self) -> bool:
        return False


@pytest.fixture
def entrada_aspirina() -> EventoEntrada:
    return EventoEntrada(
        tipo=TipoEvento.ADMINISTRACION_MEDICAMENTO,
        medicamento="aspirina 100 mg",
        profesional_id="CMP-012345",
        especialidad="medicina general",
        lat=-15.8402,
        lon=-70.0219,
        timestamp=datetime(2026, 11, 30, 9, 15, tzinfo=LIMA),
    )


@pytest.fixture
def cuerpo_aspirina() -> dict[str, object]:
    return {
        "tipo": "administracion_medicamento",
        "medicamento": "aspirina 100 mg",
        "profesional_id": "CMP-012345",
        "especialidad": "medicina general",
        "lat": -15.8402,
        "lon": -70.0219,
        "timestamp": "2026-11-30T09:15:00-05:00",
    }


@pytest.fixture
def cliente() -> TestClient:
    config = Config(service_name="eventos-trazabilidad", version="0.1.0", nodo="sur")
    return TestClient(crear_app(config=config))


@pytest.fixture
def cliente_sin_base() -> TestClient:
    config = Config(service_name="eventos-trazabilidad", version="0.1.0", nodo="sur")
    return TestClient(crear_app(config=config, repositorio=RepositorioSinBase()))


@pytest.fixture
def cliente_sin_broker() -> TestClient:
    config = Config(service_name="eventos-trazabilidad", version="0.1.0", nodo="sur")
    return TestClient(crear_app(config=config, publicador=PublicadorSinBroker()))
