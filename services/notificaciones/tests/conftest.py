from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from infrastructure.config import Config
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
def cliente() -> TestClient:
    config = Config(
        service_name="notificaciones",
        version="0.1.0",
        nodo="sur",
        rabbitmq_url="amqp://guest:guest@localhost:5672/",
        smtp_host="localhost",
        smtp_port=1025,
        padron_url="http://localhost:8081",
    )
    return TestClient(crear_app(config=config))
