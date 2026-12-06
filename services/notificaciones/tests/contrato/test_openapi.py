"""NOT-01: el contrato `api/openapi.yaml` y la implementación no pueden divergir."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
import yaml
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from openapi_spec_validator import validate
from pydantic import BaseModel
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from api.esquemas import Campana, CampanaCrear
from domain.campana import EstadoCampana
from domain.plantilla import MARCADORES
from main import crear_app

CONTRATO = Path(__file__).resolve().parents[2] / "api" / "openapi.yaml"
URI = "urn:ated:notificaciones:openapi"
METODOS_HTTP = {"get", "post", "put", "patch", "delete"}


@pytest.fixture(scope="module")
def contrato() -> dict[str, Any]:
    datos: dict[str, Any] = yaml.safe_load(CONTRATO.read_text(encoding="utf-8"))
    return datos


@pytest.fixture(scope="module")
def registro(contrato: dict[str, Any]) -> Registry:
    return Registry().with_resource(
        URI, Resource.from_contents(contrato, default_specification=DRAFT202012)
    )


def errores(registro: Registry, esquema: str, instancia: object) -> list[str]:
    validador = Draft202012Validator(
        {"$ref": f"{URI}#/components/schemas/{esquema}"}, registry=registro
    )
    return [f"{list(e.absolute_path)}: {e.message}" for e in validador.iter_errors(instancia)]


def cumple(registro: Registry, esquema: str, instancia: object) -> None:
    assert errores(registro, esquema, instancia) == []


def operaciones(paths: dict[str, dict[str, Any]]) -> set[tuple[str, str]]:
    return {
        (ruta, metodo)
        for ruta, ops in paths.items()
        for metodo in ops
        if metodo in METODOS_HTTP
    }


def test_contrato_es_openapi_valido(contrato: dict[str, Any]) -> None:
    validate(contrato)


def test_contrato_y_app_exponen_las_mismas_operaciones(contrato: dict[str, Any]) -> None:
    assert operaciones(contrato["paths"]) == operaciones(crear_app().openapi()["paths"])


def test_estados_del_contrato_coinciden_con_el_dominio(contrato: dict[str, Any]) -> None:
    enum = contrato["components"]["schemas"]["EstadoCampana"]["enum"]

    assert enum == [e.value for e in EstadoCampana]


def test_marcadores_documentados_coinciden_con_el_dominio(contrato: dict[str, Any]) -> None:
    descripcion = contrato["components"]["schemas"]["Mensaje"]["description"]

    for marcador in MARCADORES:
        assert f"`{{{marcador}}}`" in descripcion


@pytest.mark.parametrize(
    ("ejemplo", "esquema", "modelo"),
    [
        ("HeladaLaLibertad", "CampanaCrear", CampanaCrear),
        ("HeladaLaLibertadCreada", "Campana", Campana),
        ("HeladaLaLibertadEnviando", "Campana", Campana),
    ],
)
def test_ejemplos_validos_en_el_contrato_y_en_la_app(
    contrato: dict[str, Any],
    registro: Registry,
    ejemplo: str,
    esquema: str,
    modelo: type[BaseModel],
) -> None:
    valor = contrato["components"]["examples"][ejemplo]["value"]

    cumple(registro, esquema, valor)
    modelo.model_validate(valor)


def test_ejemplo_enviando_cuadra_los_contadores(contrato: dict[str, Any]) -> None:
    avance = contrato["components"]["examples"]["HeladaLaLibertadEnviando"]["value"]["avance"]

    assert avance["enviados"] + avance["fallidos"] + avance["pendientes"] == avance["total"]


@pytest.mark.parametrize(
    "campana",
    [
        {"criterios": {}},  # minProperties: 1
        {"criterios": {"cultivo": None}},  # los criterios no admiten null
        {"mensaje": {"asunto": "x", "cuerpo": "x" * 2001}},
    ],
)
def test_contrato_y_app_rechazan_lo_mismo(
    registro: Registry, cliente: TestClient, cuerpo_campana: dict[str, Any],
    campana: dict[str, Any],
) -> None:
    cuerpo = {**cuerpo_campana, **campana}

    assert errores(registro, "CampanaCrear", cuerpo)
    assert cliente.post("/api/v1/campanas", json=cuerpo).status_code == 422


@pytest.mark.parametrize("ruta", ["/health", "/ready"])
def test_salud_cumple_contrato(registro: Registry, cliente: TestClient, ruta: str) -> None:
    cumple(registro, "Salud", cliente.get(ruta).json())


@pytest.mark.parametrize(
    ("metodo", "ruta", "cuerpo", "estado"),
    [
        ("GET", "/api/v1/campanas/no-es-uuid", None, 422),
        ("POST", "/api/v1/campanas", {"nombre": "x"}, 422),
        ("GET", "/no-existe", None, 404),
        # Mientras NOT-03 y NOT-05 no estén listos, las operaciones responden 501.
        ("GET", f"/api/v1/campanas/{uuid4()}", None, 501),
    ],
)
def test_errores_cumplen_problem_details_del_contrato(
    registro: Registry,
    cliente: TestClient,
    metodo: str,
    ruta: str,
    cuerpo: dict[str, Any] | None,
    estado: int,
) -> None:
    r = cliente.request(metodo, ruta, json=cuerpo)

    assert r.status_code == estado
    assert r.headers["content-type"].startswith("application/problem+json")
    cumple(registro, "Problema", r.json())


def test_respuestas_devuelven_traceparent_con_el_patron_del_contrato(
    contrato: dict[str, Any], cliente: TestClient
) -> None:
    patron = contrato["components"]["headers"]["Traceparent"]["schema"]["pattern"]

    assert Draft202012Validator({"pattern": patron}).is_valid(
        cliente.get("/health").headers["traceparent"]
    )


def test_el_contrato_detecta_respuestas_incompatibles(registro: Registry) -> None:
    assert errores(registro, "Salud", {"status": "UP"})
    assert errores(registro, "CampanaCrear", {"nombre": "x", "extra": 1})
    assert errores(registro, "Avance", {"total": -1, "enviados": 0, "fallidos": 0,
                                         "pendientes": 0, "mensajes_por_segundo": 0})
