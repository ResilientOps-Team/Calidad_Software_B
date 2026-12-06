"""Publica `evento.registrado` en RabbitMQ (EVT-10, ADR 0004).

Topología, declarada de forma idempotente al abrir el canal:

    exchange `eventos` (topic, durable) --evento.registrado--> cola `evento.registrado` (durable)

- Mensajes persistentes y confirmaciones del editor: `publicar` vuelve cuando el broker ya guardó
  el mensaje en la cola; si no lo confirma, lanza `PublicacionFallida`.
- `mandatory=True`: si la cola dejara de estar enlazada, el broker devuelve el mensaje en lugar de
  descartarlo en silencio; se reconecta, se vuelve a declarar la topología y se reintenta.
- La cabecera `traceparent` lleva el `trace_id` de la petición que registró el evento (estándar
  de trazabilidad del chasis).
- `pika.BlockingConnection` no es seguro entre hilos: un cerrojo serializa el uso (la API atiende
  en un pool de hilos). Si la conexión cayó (por ejemplo, el broker la cerró tras un rato sin
  latidos), se reabre una vez antes de dar el error.
- No se conecta hasta el primer uso: la API arranca aunque el broker aún no responda y `/ready`
  lo informa.
"""

from __future__ import annotations

import contextlib
import json
import threading
from collections.abc import Callable
from typing import Any, TypeVar

import pika
from pika.exceptions import AMQPError

from domain.errores import PublicacionFallida
from domain.evento import Evento
from infrastructure.mensaje_evento import TIPO_MENSAJE, cuerpo_evento_registrado, nuevo_traceparent

T = TypeVar("T")
# pika envuelve casi todos los fallos de red en AMQPError, pero no todos: un nombre de host que no
# resuelve llega como socket.gaierror (OSError). Ambos significan "el broker no está".
FALLOS_BROKER = (AMQPError, OSError)

EXCHANGE = "eventos"
ROUTING_KEY = TIPO_MENSAJE
COLA = TIPO_MENSAJE
PERSISTENTE = 2
TIEMPO_ESPERA_S = 5  # conexión y socket: /ready no debe colgarse si el broker no contesta


def _conexion_pika(url: str) -> Any:
    parametros = pika.URLParameters(url)
    parametros.socket_timeout = TIEMPO_ESPERA_S
    parametros.blocked_connection_timeout = TIEMPO_ESPERA_S  # broker sin memoria o disco
    parametros.connection_attempts = 1
    return pika.BlockingConnection(parametros)


class PublicadorEventosRabbitMQ:
    def __init__(
        self,
        url: str,
        *,
        servicio: str,
        abrir_conexion: Callable[[], Any] | None = None,
    ) -> None:
        self._abrir = abrir_conexion or (lambda: _conexion_pika(url))
        self._servicio = servicio
        self._cerrojo = threading.RLock()
        self._conexion: Any = None
        self._canal: Any = None

    # -- puerto PublicadorEventos ------------------------------------------------------------

    def publicar(self, evento: Evento) -> None:
        cuerpo = json.dumps(cuerpo_evento_registrado(evento)).encode()
        propiedades = pika.BasicProperties(
            content_type="application/json",
            content_encoding="utf-8",
            delivery_mode=PERSISTENTE,
            message_id=str(evento.id),
            type=TIPO_MENSAJE,
            app_id=self._servicio,
            timestamp=int(evento.registrado_en.timestamp()),
            headers={"traceparent": nuevo_traceparent(evento.trace_id)},
        )

        def operacion(canal: Any) -> None:
            canal.basic_publish(
                exchange=EXCHANGE,
                routing_key=ROUTING_KEY,
                body=cuerpo,
                properties=propiedades,
                mandatory=True,
            )

        try:
            self._ejecutar(operacion)
        except FALLOS_BROKER as error:
            raise PublicacionFallida(
                f"RabbitMQ no confirmó {TIPO_MENSAJE} del evento {evento.id}: {error!r}"
            ) from error

    def disponible(self) -> bool:
        try:
            self._ejecutar(lambda _canal: self._conexion.process_data_events(time_limit=0))
        except FALLOS_BROKER:
            return False
        return True

    # -- ciclo de vida -----------------------------------------------------------------------

    def cerrar(self) -> None:
        with self._cerrojo:
            self._reiniciar()

    # -- internos ----------------------------------------------------------------------------

    def _ejecutar(self, operacion: Callable[[Any], T]) -> T:
        with self._cerrojo:
            try:
                return operacion(self._obtener_canal())
            except FALLOS_BROKER:
                self._reiniciar()
                return operacion(self._obtener_canal())

    def _obtener_canal(self) -> Any:
        if self._canal is None:
            conexion = self._abrir()
            canal = conexion.channel()
            canal.confirm_delivery()
            canal.exchange_declare(exchange=EXCHANGE, exchange_type="topic", durable=True)
            canal.queue_declare(queue=COLA, durable=True)
            canal.queue_bind(queue=COLA, exchange=EXCHANGE, routing_key=ROUTING_KEY)
            self._conexion, self._canal = conexion, canal
        return self._canal

    def _reiniciar(self) -> None:
        if self._conexion is not None:
            with contextlib.suppress(*FALLOS_BROKER):  # puede estar ya cerrada
                self._conexion.close()
        self._conexion = None
        self._canal = None
