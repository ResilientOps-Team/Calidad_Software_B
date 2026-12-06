from __future__ import annotations

import copy
from typing import Any

import pytest
from fastapi.testclient import TestClient

from infrastructure.config import Config
from main import crear_app

CAMPANA_FRESA: dict[str, Any] = {
    "nombre": "Helada · productores de fresa de La Libertad",
    "criterios": {"cultivo": "fresa", "region": "LA LIBERTAD"},
    "mensaje": {
        "asunto": "Alerta de helada en {region}",
        "cuerpo": "Estimado(a) {nombres}: se pronostican heladas. Proteja su cultivo de {cultivo}.",
    },
}


@pytest.fixture
def config() -> Config:
    return Config(service_name="notificaciones", version="0.1.0", nodo="sur")


@pytest.fixture
def cliente(config: Config) -> TestClient:
    return TestClient(crear_app(config=config))


@pytest.fixture
def cuerpo_campana() -> dict[str, Any]:
    return copy.deepcopy(CAMPANA_FRESA)
