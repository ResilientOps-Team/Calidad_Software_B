"""CockroachDB (EVT-09) y RabbitMQ (EVT-10) reales para las pruebas de integración (Testcontainers).

- Sin Docker, en local las pruebas se omiten; en CI (`CI=true`, lo define GitHub Actions)
  fallan, para que nunca pasen en verde sin haberse ejecutado.
- `ATED_DB_TEST_URL` / `ATED_RABBITMQ_TEST_URL` usan una base o un broker ya levantados (por
  ejemplo, los del compose) en lugar de los contenedores.
- Cada contenedor se levanta solo si alguna prueba lo pide.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

import pika
import pytest
from docker.errors import DockerException
from sqlalchemy import create_engine, make_url, text
from testcontainers.community.cockroachdb import CockroachDBContainer
from testcontainers.community.rabbitmq import RabbitMqContainer

from infrastructure.config import url_sqlalchemy
from infrastructure.migrar import aplicar_migraciones
from infrastructure.publicador_rabbitmq import COLA
from infrastructure.repositorio_cockroach import RepositorioEventosCockroach

# Las mismas versiones que deploy/docker-compose.yml.
IMAGEN = "cockroachdb/cockroach:v24.2.5"
IMAGEN_RABBITMQ = "rabbitmq:3.13-management-alpine"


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


# -- RabbitMQ (EVT-10) ---------------------------------------------------------------------


@dataclass(frozen=True)
class BrokerPrueba:
    url: str
    # Corta todas las conexiones desde el broker; None si el broker no es un contenedor propio.
    cortar_conexiones: Callable[[], None] | None


@pytest.fixture(scope="session")
def broker() -> Iterator[BrokerPrueba]:
    if url := os.getenv("ATED_RABBITMQ_TEST_URL"):
        yield BrokerPrueba(url, None)
        return

    contenedor = RabbitMqContainer(IMAGEN_RABBITMQ, username="ated", password="ated-prueba")
    try:
        contenedor.start()
    except DockerException as error:
        _sin_docker(str(error))
    parametros = contenedor.get_connection_params()
    url = f"amqp://ated:ated-prueba@{parametros.host}:{parametros.port}/"

    def cortar() -> None:
        resultado = contenedor.exec(["rabbitmqctl", "close_all_connections", "prueba"])
        assert resultado.exit_code == 0, resultado.output

    try:
        yield BrokerPrueba(url, cortar)
    finally:
        contenedor.stop()


@pytest.fixture
def leer_cola(broker: BrokerPrueba) -> Callable[[], list[tuple[object, bytes]]]:
    """Vacía la cola `evento.registrado` antes de la prueba y devuelve un lector de la cola.

    Cada lectura abre su propia conexión: así sobrevive a `cortar_conexiones`.
    """

    def con_canal(operacion: Callable[[Any], Any]) -> Any:
        conexion = pika.BlockingConnection(pika.URLParameters(broker.url))
        try:
            canal = conexion.channel()
            canal.queue_declare(queue=COLA, durable=True)
            return operacion(canal)
        finally:
            conexion.close()

    def vaciar_y_leer(canal: Any) -> list[tuple[object, bytes]]:
        mensajes = []
        while True:
            entrega, propiedades, cuerpo = canal.basic_get(queue=COLA, auto_ack=True)
            if entrega is None:
                return mensajes
            mensajes.append((propiedades, cuerpo))

    con_canal(lambda canal: canal.queue_purge(COLA))
    return lambda: con_canal(vaciar_y_leer)
