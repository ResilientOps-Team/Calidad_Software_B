"""EVT-09: `ATED_REPOSITORIO` decide dónde se guardan los eventos."""

from __future__ import annotations

import pytest

from infrastructure.config import Config
from infrastructure.fabrica_repositorio import crear_repositorio
from infrastructure.repositorio_cockroach import RepositorioEventosCockroach
from infrastructure.repositorio_memoria import RepositorioEventosEnMemoria


def _config(repositorio: str) -> Config:
    return Config(
        service_name="eventos-trazabilidad",
        version="0.1.0",
        nodo="centro",
        repositorio=repositorio,
        # Puerto cerrado: si la fábrica se conectara al crear el repositorio, fallaría.
        db_url="cockroachdb+psycopg://eventos@127.0.0.1:1/eventos?sslmode=disable",
    )


def test_memoria_crea_el_repositorio_en_memoria() -> None:
    assert isinstance(crear_repositorio(_config("memoria")), RepositorioEventosEnMemoria)


def test_cockroach_crea_el_repositorio_sin_conectarse_todavia() -> None:
    repositorio = crear_repositorio(_config("cockroach"))

    assert isinstance(repositorio, RepositorioEventosCockroach)
    repositorio.cerrar()


def test_un_repositorio_desconocido_es_un_error_de_configuracion() -> None:
    with pytest.raises(ValueError, match="ATED_REPOSITORIO"):
        crear_repositorio(_config("archivo"))
