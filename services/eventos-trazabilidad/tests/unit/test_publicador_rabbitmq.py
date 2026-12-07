"""EVT-10: adaptador RabbitMQ del puerto PublicadorEventos, contra una conexión falsa (sin broker).

El viaje real por RabbitMQ está en tests/integracion/test_publicador_rabbitmq_real.py.
"""

from __future__ import annotations

import json
import socket
from typing import Any

import pytest
from pika.exceptions import AMQPConnectionError, StreamLostError

from domain.errores import PublicacionFallida
from domain.evento import DatosDerivados, Evento, EventoEntrada
from infrastructure.publicador_rabbitmq import (
    COLA,
    EXCHANGE,
    PERSISTENTE,
    ROUTING_KEY,
    PublicadorEventosRabbitMQ,
)

TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"


class CanalFalso:
    def __init__(self, fallos_al_publicar: int = 0) -> None:
        self.confirmaciones = False
        self.exchanges: list[dict[str, Any]] = []
        self.colas: list[dict[str, Any]] = []
        self.enlaces: list[dict[str, Any]] = []
        self.publicaciones: list[dict[str, Any]] = []
        self._fallos = fallos_al_publicar

    def confirm_delivery(self) -> None:
        self.confirmaciones = True

    def exchange_declare(self, **argumentos: Any) -> None:
        self.exchanges.append(argumentos)

    def queue_declare(self, **argumentos: Any) -> None:
        self.colas.append(argumentos)

    def queue_bind(self, **argumentos: Any) -> None:
        self.enlaces.append(argumentos)

    def basic_publish(self, **argumentos: Any) -> None:
        if self._fallos:
            self._fallos -= 1
            raise StreamLostError("conexión cortada")
        self.publicaciones.append(argumentos)


class ConexionFalsa:
    def __init__(self, canal: CanalFalso, *, viva: bool = True) -> None:
        self.canal_falso = canal
        self.viva = viva
        self.cerrada = False

    def channel(self) -> CanalFalso:
        return self.canal_falso

    def process_data_events(self, time_limit: float = 0) -> None:
        if not self.viva:
            raise StreamLostError("conexión cortada")

    def close(self) -> None:
        self.cerrada = True


class Broker:
    """Entrega conexiones falsas en orden; cuenta cuántas se abrieron."""

    def __init__(self, *conexiones: ConexionFalsa | Exception) -> None:
        self._conexiones = list(conexiones)
        self.aperturas = 0

    def abrir(self) -> ConexionFalsa:
        self.aperturas += 1
        siguiente = self._conexiones.pop(0) if len(self._conexiones) > 1 else self._conexiones[0]
        if isinstance(siguiente, Exception):
            raise siguiente
        return siguiente


def _publicador(broker: Broker) -> PublicadorEventosRabbitMQ:
    return PublicadorEventosRabbitMQ(
        "amqp://x", servicio="eventos-trazabilidad", abrir_conexion=broker.abrir
    )


def _evento(entrada: EventoEntrada) -> Evento:
    return Evento(
        entrada=entrada, derivados=DatosDerivados(region="PUNO"), trace_id=TRACE, nodo="sur"
    )


def test_no_se_conecta_hasta_publicar() -> None:
    broker = Broker(ConexionFalsa(CanalFalso()))

    _publicador(broker)

    assert broker.aperturas == 0


def test_publica_en_el_exchange_con_la_clave_evento_registrado(
    entrada_aspirina: EventoEntrada,
) -> None:
    canal = CanalFalso()
    evento = _evento(entrada_aspirina)

    _publicador(Broker(ConexionFalsa(canal))).publicar(evento)

    (publicacion,) = canal.publicaciones
    assert publicacion["exchange"] == EXCHANGE
    assert publicacion["routing_key"] == ROUTING_KEY == "evento.registrado"
    # mandatory: si nadie recibe el mensaje, el broker lo devuelve en lugar de descartarlo
    assert publicacion["mandatory"] is True
    assert json.loads(publicacion["body"])["id"] == str(evento.id)


def test_el_mensaje_lleva_traceparent_con_el_trace_id_del_evento(
    entrada_aspirina: EventoEntrada,
) -> None:
    canal = CanalFalso()

    _publicador(Broker(ConexionFalsa(canal))).publicar(_evento(entrada_aspirina))

    propiedades = canal.publicaciones[0]["properties"]
    assert propiedades.headers["traceparent"].split("-")[1] == TRACE


def test_el_mensaje_es_persistente_y_se_identifica(entrada_aspirina: EventoEntrada) -> None:
    canal = CanalFalso()
    evento = _evento(entrada_aspirina)

    _publicador(Broker(ConexionFalsa(canal))).publicar(evento)

    propiedades = canal.publicaciones[0]["properties"]
    assert propiedades.delivery_mode == PERSISTENTE
    assert propiedades.content_type == "application/json"
    assert propiedades.message_id == str(evento.id)
    assert propiedades.type == "evento.registrado"
    assert propiedades.app_id == "eventos-trazabilidad"
    assert propiedades.timestamp == int(evento.registrado_en.timestamp())


def test_espera_la_confirmacion_del_broker(entrada_aspirina: EventoEntrada) -> None:
    canal = CanalFalso()

    _publicador(Broker(ConexionFalsa(canal))).publicar(_evento(entrada_aspirina))

    assert canal.confirmaciones is True


def test_declara_la_topologia_durable_una_sola_vez(entrada_aspirina: EventoEntrada) -> None:
    canal = CanalFalso()
    publicador = _publicador(Broker(ConexionFalsa(canal)))

    publicador.publicar(_evento(entrada_aspirina))
    publicador.publicar(_evento(entrada_aspirina))

    assert canal.exchanges == [{"exchange": EXCHANGE, "exchange_type": "topic", "durable": True}]
    assert canal.colas == [{"queue": COLA, "durable": True}]
    assert canal.enlaces == [{"queue": COLA, "exchange": EXCHANGE, "routing_key": ROUTING_KEY}]
    assert len(canal.publicaciones) == 2


def test_si_la_conexion_cayo_reconecta_una_vez_y_publica(entrada_aspirina: EventoEntrada) -> None:
    caida = CanalFalso(fallos_al_publicar=1)
    nueva = CanalFalso()
    broker = Broker(ConexionFalsa(caida), ConexionFalsa(nueva))

    _publicador(broker).publicar(_evento(entrada_aspirina))

    assert broker.aperturas == 2
    assert len(nueva.publicaciones) == 1
    assert nueva.exchanges, "tras reconectar vuelve a declarar la topología"


def test_si_falla_tambien_tras_reconectar_lanza_publicacion_fallida(
    entrada_aspirina: EventoEntrada,
) -> None:
    broker = Broker(ConexionFalsa(CanalFalso(fallos_al_publicar=5)))

    with pytest.raises(PublicacionFallida):
        _publicador(broker).publicar(_evento(entrada_aspirina))


def test_sin_broker_lanza_publicacion_fallida(entrada_aspirina: EventoEntrada) -> None:
    broker = Broker(AMQPConnectionError("connection refused"))

    with pytest.raises(PublicacionFallida):
        _publicador(broker).publicar(_evento(entrada_aspirina))


@pytest.mark.parametrize(
    "error",
    [
        # pika no envuelve todos los fallos de red en AMQPError: el DNS llega como OSError.
        socket.gaierror(-2, "Name or service not known"),
        ConnectionRefusedError(111, "Connection refused"),
    ],
)
def test_un_fallo_de_red_fuera_de_pika_tambien_es_publicacion_fallida(
    error: OSError, entrada_aspirina: EventoEntrada
) -> None:
    publicador = _publicador(Broker(error))

    with pytest.raises(PublicacionFallida):
        publicador.publicar(_evento(entrada_aspirina))
    assert publicador.disponible() is False


def test_disponible_si_la_conexion_responde() -> None:
    assert _publicador(Broker(ConexionFalsa(CanalFalso()))).disponible() is True


def test_disponible_reconecta_si_la_conexion_anterior_cayo() -> None:
    broker = Broker(ConexionFalsa(CanalFalso(), viva=False), ConexionFalsa(CanalFalso()))

    assert _publicador(broker).disponible() is True
    assert broker.aperturas == 2


def test_no_disponible_sin_broker() -> None:
    assert _publicador(Broker(AMQPConnectionError("refused"))).disponible() is False


def test_cerrar_cierra_la_conexion_abierta(entrada_aspirina: EventoEntrada) -> None:
    conexion = ConexionFalsa(CanalFalso())
    publicador = _publicador(Broker(conexion))
    publicador.publicar(_evento(entrada_aspirina))

    publicador.cerrar()

    assert conexion.cerrada is True


def test_cerrar_sin_haber_conectado_no_falla() -> None:
    _publicador(Broker(AMQPConnectionError("refused"))).cerrar()
