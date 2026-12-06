"""Un CockroachDB real para las pruebas de integración (EVT-09), levantado con Testcontainers.

- Sin Docker, en local las pruebas se omiten; en CI (`CI=true`, lo define GitHub Actions)
  fallan, para que nunca pasen en verde sin haberse ejecutado.
- `ATED_DB_TEST_URL` usa una base ya levantada (por ejemplo, la del compose) en lugar del
  contenedor.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterator

import pytest
from docker.errors import DockerException
from sqlalchemy import create_engine, make_url, text
from testcontainers.community.cockroachdb import CockroachDBContainer

from infrastructure.config import url_sqlalchemy
from infrastructure.migrar import aplicar_migraciones
from infrastructure.repositorio_cockroach import RepositorioEventosCockroach

# La misma versión que deploy/docker-compose.yml.
IMAGEN = "cockroachdb/cockroach:v24.2.5"


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        if "tests/integracion" in item.path.as_posix():
            item.add_marker(pytest.mark.integracion)


def _sin_docker(motivo: str) -> None:
    if os.getenv("CI"):
        pytest.fail(f"Las pruebas de integración son obligatorias en CI: {motivo}")
    pytest.skip(f"sin Docker para Testcontainers: {motivo}")


@pytest.fixture(scope="session")
def url_cockroach() -> Iterator[str]:
    """URL de una base vacía de CockroachDB, sin migrar."""
    if url := os.getenv("ATED_DB_TEST_URL"):
        yield url_sqlalchemy(url)
        return

    contenedor = CockroachDBContainer(
        IMAGEN,
        username="eventos",
        password="eventos-prueba",
        dbname="eventos",
        dialect="cockroachdb+psycopg",
    )
    try:
        contenedor.start()
    except DockerException as error:
        _sin_docker(str(error))
    try:
        yield contenedor.get_connection_url()
    finally:
        contenedor.stop()


@pytest.fixture
def nueva_base(url_cockroach: str) -> Callable[[str], str]:
    """Crea (o vacía) otra base en el mismo nodo y devuelve su URL."""

    def crear(nombre: str) -> str:
        motor = create_engine(url_cockroach)
        try:
            with motor.begin() as conexion:
                conexion.execute(text(f"DROP DATABASE IF EXISTS {nombre} CASCADE"))
                conexion.execute(text(f"CREATE DATABASE {nombre}"))
        finally:
            motor.dispose()
        return make_url(url_cockroach).set(database=nombre).render_as_string(hide_password=False)

    return crear


@pytest.fixture(scope="session")
def url_migrada(url_cockroach: str) -> str:
    aplicar_migraciones(url_cockroach)
    return url_cockroach


@pytest.fixture
def repo(url_migrada: str) -> Iterator[RepositorioEventosCockroach]:
    """Repositorio sobre la tabla `eventos` vacía."""
    repositorio = RepositorioEventosCockroach(url_migrada)
    motor = create_engine(url_migrada)
    try:
        with motor.begin() as conexion:
            conexion.execute(text("TRUNCATE eventos"))
    finally:
        motor.dispose()
    yield repositorio
    repositorio.cerrar()
