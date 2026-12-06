"""EVT-09: la configuración elige el repositorio y arma la URL de CockroachDB."""

from __future__ import annotations

import pytest

from infrastructure.config import Config, url_sqlalchemy

VARIABLES = (
    "ATED_REPOSITORIO",
    "ATED_DATABASE_URL",
    "ATED_DB_HOST",
    "ATED_DB_PORT",
    "ATED_DB_NAME",
    "ATED_DB_USER",
)


@pytest.fixture(autouse=True)
def entorno_limpio(monkeypatch: pytest.MonkeyPatch) -> None:
    for variable in VARIABLES:
        monkeypatch.delenv(variable, raising=False)


def test_por_defecto_usa_memoria_y_la_base_del_compose() -> None:
    config = Config.desde_entorno()

    assert config.repositorio == "memoria"
    assert config.db_url == "cockroachdb+psycopg://eventos@haproxy:26257/eventos?sslmode=disable"


def test_arma_la_url_con_las_variables_del_compose(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ATED_REPOSITORIO", "cockroach")
    monkeypatch.setenv("ATED_DB_HOST", "localhost")
    monkeypatch.setenv("ATED_DB_PORT", "26258")
    monkeypatch.setenv("ATED_DB_NAME", "eventos_sur")
    monkeypatch.setenv("ATED_DB_USER", "lector")

    config = Config.desde_entorno()

    assert config.repositorio == "cockroach"
    assert config.db_url == (
        "cockroachdb+psycopg://lector@localhost:26258/eventos_sur?sslmode=disable"
    )


def test_ated_database_url_tiene_prioridad(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ATED_DB_HOST", "ignorado")
    monkeypatch.setenv("ATED_DATABASE_URL", "postgresql://u:p@db:26257/eventos?sslmode=require")

    assert Config.desde_entorno().db_url == (
        "cockroachdb+psycopg://u:p@db:26257/eventos?sslmode=require"
    )


@pytest.mark.parametrize(
    ("url", "esperada"),
    [
        ("postgresql://u@h:26257/e", "cockroachdb+psycopg://u@h:26257/e"),
        ("postgres://u@h:26257/e", "cockroachdb+psycopg://u@h:26257/e"),
        ("cockroachdb://u@h:26257/e", "cockroachdb+psycopg://u@h:26257/e"),
        ("cockroachdb+psycopg://u@h:26257/e", "cockroachdb+psycopg://u@h:26257/e"),
        ("sqlite://", "sqlite://"),
    ],
)
def test_url_sqlalchemy_usa_el_dialecto_de_cockroachdb(url: str, esperada: str) -> None:
    assert url_sqlalchemy(url) == esperada
