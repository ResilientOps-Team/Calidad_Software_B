"""Pact de notificaciones (consumidor) contra padron-ciudadano (proveedor) — NOT-06.

Registra lo que notificaciones usa del padrón: `GET /productores` filtrado por cultivo y región,
paginado. Al terminar escribe `services/padron-ciudadano/pacts/notificaciones.json`, que el CI
del padrón verifica contra su API (chassis/build-logic/ci/pacts.md).
"""

from __future__ import annotations

import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest
from pact import Pact, match

from domain.campana import CriteriosSegmentacion
from infrastructure.padron_http import ClientePadronHttp

RAIZ = Path(__file__).resolve().parents[4]
PACTS_PROVEEDOR = RAIZ / "services" / "padron-ciudadano" / "pacts"


@pytest.fixture(scope="module")
def carpeta_pacts(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
    """Reúne los pacts de todas las pruebas y publica el archivo final al terminar el módulo."""
    carpeta = tmp_path_factory.mktemp("pacts")
    yield carpeta
    PACTS_PROVEEDOR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(
        carpeta / "notificaciones-padron-ciudadano.json", PACTS_PROVEEDOR / "notificaciones.json"
    )


@pytest.fixture
def pact(carpeta_pacts: Path) -> Iterator[Pact]:
    # Un Pact por prueba: pact-python no admite reutilizarlo tras `serve()`. Los archivos que
    # escribe cada uno se fusionan en la misma carpeta.
    contrato = Pact("notificaciones", "padron-ciudadano").with_specification("V4")
    yield contrato
    contrato.write_file(carpeta_pacts)


def _productor() -> dict[str, object]:
    return {
        "id": match.str("P-0001"),
        "cultivo": match.str("fresa"),
        "region": match.str("PUNO"),
        "correo": match.regex("productor1@ejemplo.pe", regex=r"^[^@\s]+@[^@\s]+$"),
    }


def test_lista_productores_de_fresa_en_puno(pact: Pact) -> None:
    (
        pact.upon_receiving("una página de productores de fresa de Puno")
        .given("existen productores de fresa en Puno")
        .with_request("GET", "/productores")
        .with_query_parameters(
            {"cultivo": "fresa", "region": "PUNO", "pagina": "1", "tamano": "50"}
        )
        .will_respond_with(200)
        .with_body(
            {"items": match.each_like(_productor()), "total": match.int(1)},
            content_type="application/json",
        )
    )

    with pact.serve() as servidor:
        cliente = ClientePadronHttp(str(servidor.url), reintentos=0)
        productores = cliente.listar_productores(
            cultivo="fresa", regiones=("PUNO",), pagina=1, tamano=50
        )

    assert productores
    assert productores[0].cultivo == "fresa"
    assert "@" in productores[0].correo


def test_cuenta_los_productores_del_segmento(pact: Pact) -> None:
    (
        pact.upon_receiving("el total de productores de fresa de Puno")
        .given("el segmento fresa en Puno tiene productores y un total")
        .with_request("GET", "/productores")
        .with_query_parameters(
            {"cultivo": "fresa", "region": "PUNO", "pagina": "1", "tamano": "1"}
        )
        .will_respond_with(200)
        .with_body(
            {"items": match.each_like(_productor()), "total": match.int(300000)},
            content_type="application/json",
        )
    )

    with pact.serve() as servidor:
        cliente = ClientePadronHttp(str(servidor.url), reintentos=0)
        total = cliente.contar_productores(CriteriosSegmentacion("fresa", ("PUNO",)))

    assert total >= 1
