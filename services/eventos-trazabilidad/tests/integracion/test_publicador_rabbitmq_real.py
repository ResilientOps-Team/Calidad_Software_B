"""EVT-10: `evento.registrado` publicado en un RabbitMQ real (Testcontainers)."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pika
import pytest
from pika.exceptions import ChannelClosedByBroker

from domain.errores import PublicacionFallida
from domain.evento import DatosDerivados, Evento, EventoEntrada
from infrastructure.publicador_rabbitmq import COLA, EXCHANGE, PublicadorEventosRabbitMQ

LectorCola = Callable[[], list[tuple[object, bytes]]]


@pytest.fixture
def publicador(broker) -> Iterator[PublicadorEventosRabbitMQ]:
    publicador = PublicadorEventosRabbitMQ(broker.url, servicio="eventos-trazabilidad")
    yield publicador
    publicador.cerrar()


def _evento(entrada: EventoEntrada) -> Evento:
    return Evento(
        entrada=entrada, derivados=DatosDerivados(region="PUNO"), trace_id=uuid4().hex, nodo="sur"
    )


def test_el_mensaje_queda_en_la_cola_con_el_mismo_trace_id(
    publicador: PublicadorEventosRabbitMQ, leer_cola: LectorCola, entrada_aspirina: EventoEntrada
) -> None:
    evento = _evento(entrada_aspirina)

    publicador.publicar(evento)

    ((propiedades, cuerpo),) = leer_cola()
    assert propiedades.headers["traceparent"].split("-")[1] == evento.trace_id
    assert json.loads(cuerpo)["trace_id"] == evento.trace_id
    assert json.loads(cuerpo)["id"] == str(evento.id)


def test_el_mensaje_es_persistente_y_json(
    publicador: PublicadorEventosRabbitMQ, leer_cola: LectorCola, entrada_aspirina: EventoEntrada
) -> None:
    evento = _evento(entrada_aspirina)

    publicador.publicar(evento)

    ((propiedades, _),) = leer_cola()
    assert propiedades.delivery_mode == 2
    assert propiedades.content_type == "application/json"
    assert propiedades.message_id == str(evento.id)
    assert propiedades.type == "evento.registrado"


def test_la_topologia_es_durable(
    publicador: PublicadorEventosRabbitMQ, broker, entrada_aspirina: EventoEntrada
) -> None:
    publicador.publicar(_evento(entrada_aspirina))

    conexion = pika.BlockingConnection(pika.URLParameters(broker.url))
    try:
        canal = conexion.channel()
        # Redeclarar con otros atributos falla (PRECONDITION_FAILED): así se comprueban.
        canal.exchange_declare(exchange=EXCHANGE, exchange_type="topic", durable=True)
        canal.queue_declare(queue=COLA, durable=True)
        with pytest.raises(ChannelClosedByBroker):
            conexion.channel().queue_declare(queue=COLA, durable=False)
    finally:
        conexion.close()


def test_publicaciones_concurrentes_no_se_pierden(
    publicador: PublicadorEventosRabbitMQ, leer_cola: LectorCola, entrada_aspirina: EventoEntrada
) -> None:
    eventos = [_evento(entrada_aspirina) for _ in range(40)]

    with ThreadPoolExecutor(max_workers=8) as hilos:
        list(hilos.map(publicador.publicar, eventos))

    recibidos = {json.loads(cuerpo)["id"] for _, cuerpo in leer_cola()}
    assert recibidos == {str(e.id) for e in eventos}


def test_si_el_broker_corta_la_conexion_reconecta_y_publica(
    publicador: PublicadorEventosRabbitMQ,
    broker,
    leer_cola: LectorCola,
    entrada_aspirina: EventoEntrada,
) -> None:
    if broker.cortar_conexiones is None:
        pytest.skip("solo con el contenedor propio de RabbitMQ")
    publicador.publicar(_evento(entrada_aspirina))
    broker.cortar_conexiones()

    segundo = _evento(entrada_aspirina)
    publicador.publicar(segundo)

    ids = [json.loads(cuerpo)["id"] for _, cuerpo in leer_cola()]
    assert str(segundo.id) in ids


def test_disponible_si_el_broker_responde(publicador: PublicadorEventosRabbitMQ) -> None:
    assert publicador.disponible() is True


def test_sin_broker_no_esta_disponible_y_publicar_falla(entrada_aspirina: EventoEntrada) -> None:
    publicador = PublicadorEventosRabbitMQ(
        "amqp://ated:ated-prueba@127.0.0.1:1/", servicio="eventos-trazabilidad"
    )
    try:
        assert publicador.disponible() is False
        with pytest.raises(PublicacionFallida):
            publicador.publicar(_evento(entrada_aspirina))
    finally:
        publicador.cerrar()
