from __future__ import annotations

from behave.model import Scenario
from behave.runner import Context
from fastapi.testclient import TestClient

from infrastructure.config import Config
from main import crear_app


def before_scenario(context: Context, scenario: Scenario) -> None:
    config = Config(service_name="eventos-trazabilidad", version="0.1.0", nodo="sur")
    context.cliente = TestClient(crear_app(config=config))
    context.ultimo_evento = None
