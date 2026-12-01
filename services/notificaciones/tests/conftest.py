from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from infrastructure.cola_memoria import ColaEnMemoria
from infrastructure.config import Config
from infrastructure.padron_memoria import PadronEnMemoria
from infrastructure.repositorio_memoria import RepositorioCampanasEnMemoria
from main import crear_app


@pytest.fixture
def cuerpo_fresas() -> dict[str, object]:
    return {
        "nombre": "Fresas para Japón",
        "plantilla": "Estimado productor, su lote de fresa fue seleccionado para exportación.",
        "criterios": {
            "cultivo": "fresa",
            "regiones": ["LA LIBERTAD", "AREQUIPA"],
        },
    }


@pytest.fixture
def app_deps() -> dict:
    return {
        "padron": PadronEnMemoria(),
        "cola": ColaEnMemoria(),
        "repositorio": RepositorioCampanasEnMemoria(),
    }


@pytest.fixture
def cliente(app_deps: dict) -> TestClient:
    config = Config(
        service_name="notificaciones",
        version="0.1.0",
        nodo="sur",
        rabbitmq_url="amqp://guest:guest@localhost:5672/",
        smtp_host="localhost",
        smtp_port=1025,
        padron_url="http://localhost:8081",
    )
    app = crear_app(
        config=config,
        padron=app_deps["padron"],
        cola=app_deps["cola"],
        repositorio=app_deps["repositorio"],
    )
    return TestClient(app)
