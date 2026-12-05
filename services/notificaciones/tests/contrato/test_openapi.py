"""NOT-01: el contrato `api/openapi.yaml` y la implementación no pueden divergir."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml
from openapi_spec_validator import validate

from domain.campana import EstadoCampana
from main import crear_app

CONTRATO = Path(__file__).resolve().parents[2] / "api" / "openapi.yaml"
METODOS_HTTP = {"get", "post", "put", "patch", "delete"}


@pytest.fixture(scope="module")
def contrato() -> dict[str, Any]:
    return yaml.safe_load(CONTRATO.read_text(encoding="utf-8"))


def test_contrato_es_openapi_valido(contrato: dict[str, Any]) -> None:
    validate(contrato)


def _operaciones(paths: dict[str, dict[str, Any]]) -> set[tuple[str, str]]:
    return {
        (ruta, metodo)
        for ruta, operaciones in paths.items()
        for metodo in operaciones
        if metodo in METODOS_HTTP
    }


def test_contrato_y_app_exponen_las_mismas_operaciones(contrato: dict[str, Any]) -> None:
    generado_por_la_app = crear_app().openapi()

    assert _operaciones(contrato["paths"]) == _operaciones(generado_por_la_app["paths"])


def test_enums_del_contrato_coinciden_con_el_dominio(contrato: dict[str, Any]) -> None:
    assert contrato["components"]["schemas"]["EstadoCampana"]["enum"] == [
        m.value for m in EstadoCampana
    ]


def test_contrato_documenta_campanas_y_salud(contrato: dict[str, Any]) -> None:
    assert "/health" in contrato["paths"]
    assert "/ready" in contrato["paths"]
    assert "/api/v1/campanas" in contrato["paths"]
    assert "/api/v1/campanas/{campana_id}" in contrato["paths"]
