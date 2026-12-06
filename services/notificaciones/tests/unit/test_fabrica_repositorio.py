from __future__ import annotations

import dataclasses

import pytest

from infrastructure.config import Config
from infrastructure.fabrica_repositorio import crear_repositorio
from infrastructure.repositorio_cockroach import RepositorioCampanasCockroach
from infrastructure.repositorio_memoria import RepositorioCampanasEnMemoria


def _config(**cambios: str) -> Config:
    base = Config(
        service_name="notificaciones",
        version="0.1.0",
        nodo="centro",
        rabbitmq_url="amqp://x",
        smtp_host="mailpit",
        smtp_port=1025,
        padron_url="http://padron:8081",
    )
    return dataclasses.replace(base, **cambios)


def test_por_defecto_el_repositorio_es_en_memoria() -> None:
    assert isinstance(crear_repositorio(_config()), RepositorioCampanasEnMemoria)


def test_con_cockroach_crea_el_adaptador_sin_conectarse_todavia() -> None:
    config = _config(repositorio="cockroach", db_url="postgresql://u@localhost:1/x")

    assert isinstance(crear_repositorio(config), RepositorioCampanasCockroach)


def test_un_repositorio_desconocido_es_un_error_claro() -> None:
    with pytest.raises(ValueError, match="mongo"):
        crear_repositorio(_config(repositorio="mongo"))


def test_la_url_de_la_base_se_arma_con_las_variables_del_compose(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ATED_DB_HOST", "haproxy")
    monkeypatch.setenv("ATED_DB_PORT", "26257")
    monkeypatch.setenv("ATED_DB_NAME", "notificaciones")
    monkeypatch.setenv("ATED_DB_USER", "notificaciones")
    monkeypatch.delenv("ATED_DATABASE_URL", raising=False)

    assert (
        Config.desde_entorno().db_url
        == "postgresql://notificaciones@haproxy:26257/notificaciones?sslmode=disable"
    )


def test_una_url_explicita_tiene_prioridad(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ATED_DATABASE_URL", "postgresql://otro@h:1/b")

    assert Config.desde_entorno().db_url == "postgresql://otro@h:1/b"


def test_el_repositorio_se_elige_por_variable_de_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ATED_REPOSITORIO", "cockroach")

    assert Config.desde_entorno().repositorio == "cockroach"
