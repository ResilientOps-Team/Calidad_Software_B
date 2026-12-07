"""EVT-10: `ATED_PUBLICADOR` decide adónde se publica `evento.registrado`."""

from __future__ import annotations

import pytest

from infrastructure.config import Config
from infrastructure.fabrica_publicador import crear_publicador
from infrastructure.publicador_memoria import PublicadorEventosEnMemoria
from infrastructure.publicador_rabbitmq import PublicadorEventosRabbitMQ


def _config(publicador: str) -> Config:
    return Config(
        service_name="eventos-trazabilidad",
        version="0.1.0",
        nodo="centro",
        publicador=publicador,
        # Puerto cerrado: si la fábrica se conectara al crear el publicador, fallaría.
        rabbitmq_url="amqp://ated:ated-dev@127.0.0.1:1/",
    )


def test_memoria_crea_el_publicador_en_memoria() -> None:
    assert isinstance(crear_publicador(_config("memoria")), PublicadorEventosEnMemoria)


def test_rabbitmq_crea_el_publicador_sin_conectarse_todavia() -> None:
    publicador = crear_publicador(_config("rabbitmq"))

    assert isinstance(publicador, PublicadorEventosRabbitMQ)
    publicador.cerrar()


def test_un_publicador_desconocido_es_un_error_de_configuracion() -> None:
    with pytest.raises(ValueError, match="ATED_PUBLICADOR"):
        crear_publicador(_config("kafka"))
