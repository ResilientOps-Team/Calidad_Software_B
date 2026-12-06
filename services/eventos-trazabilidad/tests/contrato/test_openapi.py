"""EVT-03: el contrato `api/openapi.yaml` y la implementación no pueden divergir."""

from __future__ import annotations

import json
from enum import StrEnum
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
import yaml
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from openapi_spec_validator import validate
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from domain.evento import MacroRegion, TipoEvento, Turno
from domain.indicadores import NivelGeografico
from infrastructure.mensaje_evento import cuerpo_evento_registrado
from main import crear_app

CONTRATO = Path(__file__).resolve().parents[2] / "api" / "openapi.yaml"
URI = "urn:ated:eventos-trazabilidad:openapi"
METODOS_HTTP = {"get", "post", "put", "patch", "delete"}


@pytest.fixture(scope="module")
def contrato() -> dict[str, Any]:
    return yaml.safe_load(CONTRATO.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def registro(contrato: dict[str, Any]) -> Registry:
    return Registry().with_resource(
        URI, Resource.from_contents(contrato, default_specification=DRAFT202012)
    )


def _errores(registro: Registry, esquema: str, instancia: object) -> list[str]:
    validador = Draft202012Validator(
        {"$ref": f"{URI}#/components/schemas/{esquema}"}, registry=registro
    )
    return [f"{list(e.absolute_path)}: {e.message}" for e in validador.iter_errors(instancia)]


def _cumple(registro: Registry, esquema: str, instancia: object) -> None:
    assert _errores(registro, esquema, instancia) == []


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


@pytest.mark.parametrize(
    ("esquema", "enum"),
    [
        ("TipoEvento", TipoEvento),
        ("MacroRegion", MacroRegion),
        ("Turno", Turno),
        ("NivelGeografico", NivelGeografico),
    ],
)
def test_enums_del_contrato_coinciden_con_el_dominio(
    contrato: dict[str, Any], esquema: str, enum: type[StrEnum]
) -> None:
    assert contrato["components"]["schemas"][esquema]["enum"] == [m.value for m in enum]


def test_campos_derivados_del_contrato_coinciden_con_la_respuesta(
    contrato: dict[str, Any], cliente: TestClient, cuerpo_aspirina: dict
) -> None:
    derivados = cliente.post("/api/v1/eventos", json=cuerpo_aspirina).json()["derivados"]
    esquema = contrato["components"]["schemas"]["DatosDerivados"]

    assert list(esquema["properties"]) == list(derivados)
    assert len(esquema["required"]) >= 20


@pytest.mark.parametrize(
    ("ejemplo", "esquema"),
    [("AspirinaPuno", "EventoCrear"), ("AspirinaPunoEnriquecida", "EventoRespuesta")],
)
def test_ejemplos_del_contrato_son_validos(
    contrato: dict[str, Any], registro: Registry, ejemplo: str, esquema: str
) -> None:
    _cumple(registro, esquema, contrato["components"]["examples"][ejemplo]["value"])


def test_ejemplo_enriquecido_coincide_con_la_app(
    contrato: dict[str, Any], cliente: TestClient, cuerpo_aspirina: dict
) -> None:
    ejemplo = contrato["components"]["examples"]["AspirinaPunoEnriquecida"]["value"]
    real = cliente.post("/api/v1/eventos", json=cuerpo_aspirina).json()

    assert real["entrada"] == ejemplo["entrada"]
    assert real["derivados"] == ejemplo["derivados"]


def test_post_y_get_evento_cumplen_contrato(
    registro: Registry, cliente: TestClient, cuerpo_aspirina: dict
) -> None:
    creado = cliente.post("/api/v1/eventos", json=cuerpo_aspirina)
    consultado = cliente.get(f"/api/v1/eventos/{creado.json()['id']}")

    assert creado.status_code == 201
    _cumple(registro, "EventoRespuesta", creado.json())
    _cumple(registro, "EventoRespuesta", consultado.json())


def test_evento_fuera_del_peru_cumple_contrato_con_nulos(
    registro: Registry, cliente: TestClient, cuerpo_aspirina: dict
) -> None:
    r = cliente.post("/api/v1/eventos", json={**cuerpo_aspirina, "lat": 40.4168, "lon": -3.7038})

    assert r.json()["derivados"]["ubigeo"] is None
    _cumple(registro, "EventoRespuesta", r.json())


@pytest.mark.parametrize("nivel", [n.value for n in NivelGeografico])
def test_indicadores_cumplen_contrato(
    registro: Registry, cliente: TestClient, cuerpo_aspirina: dict, nivel: str
) -> None:
    cliente.post("/api/v1/eventos", json=cuerpo_aspirina)

    r = cliente.get("/api/v1/indicadores", params={"nivel": nivel, "desde": "2026-11-01"})

    assert r.json()["indicadores"]
    _cumple(registro, "IndicadoresRespuesta", r.json())


@pytest.mark.parametrize("ruta", ["/health", "/ready"])
def test_salud_cumple_contrato(registro: Registry, cliente: TestClient, ruta: str) -> None:
    _cumple(registro, "Salud", cliente.get(ruta).json())


@pytest.mark.parametrize(
    ("metodo", "ruta", "cuerpo", "estado"),
    [
        ("GET", f"/api/v1/eventos/{uuid4()}", None, 404),
        ("GET", "/api/v1/eventos/no-es-uuid", None, 422),
        ("POST", "/api/v1/eventos", {"tipo": "otro"}, 422),
        ("GET", "/api/v1/indicadores?nivel=pais", None, 422),
    ],
)
def test_errores_cumplen_problem_details_del_contrato(
    registro: Registry,
    cliente: TestClient,
    metodo: str,
    ruta: str,
    cuerpo: dict | None,
    estado: int,
) -> None:
    r = cliente.request(metodo, ruta, json=cuerpo)

    assert r.status_code == estado
    assert r.headers["content-type"].startswith("application/problem+json")
    _cumple(registro, "Problema", r.json())


def test_ready_sin_base_cumple_el_503_del_contrato(
    contrato: dict[str, Any], registro: Registry, cliente_sin_base: TestClient
) -> None:
    r = cliente_sin_base.get("/ready")

    assert r.status_code == 503
    assert "503" in contrato["paths"]["/ready"]["get"]["responses"]
    _cumple(registro, "Problema", r.json())


def test_el_mensaje_evento_registrado_cumple_el_esquema_evento_respuesta(
    registro: Registry, cliente: TestClient, cuerpo_aspirina: dict
) -> None:
    """EVT-10: el cuerpo publicado en RabbitMQ es el mismo recurso que devuelve la API."""
    creado = cliente.post("/api/v1/eventos", json=cuerpo_aspirina).json()
    (evento,) = cliente.app.state.publicador.publicados

    cuerpo = json.loads(json.dumps(cuerpo_evento_registrado(evento)))

    _cumple(registro, "EventoRespuesta", cuerpo)
    assert cuerpo["id"] == creado["id"]
    assert cuerpo["derivados"] == creado["derivados"]


def test_respuestas_devuelven_traceparent_con_el_patron_del_contrato(
    contrato: dict[str, Any], cliente: TestClient
) -> None:
    patron = contrato["components"]["headers"]["Traceparent"]["schema"]["pattern"]

    r = cliente.get("/health")

    assert Draft202012Validator({"pattern": patron}).is_valid(r.headers["traceparent"])


def test_el_contrato_detecta_respuestas_incompatibles(registro: Registry) -> None:
    assert _errores(registro, "Salud", {"status": "UP"})
    assert _errores(registro, "EventoCrear", {"tipo": "vacunacion", "extra": 1})
