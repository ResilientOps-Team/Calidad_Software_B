"""Adaptador RabbitMQ del puerto `ColaMensajes` (ADR 0004).

- Colas durables y mensajes persistentes: sobreviven a un reinicio del broker.
- Confirmaciones del editor: `publicar` vuelve cuando el broker ya encoló el mensaje.
- Ack manual: un mensaje consumido sigue en el broker hasta confirmarse, así que si el worker
  cae a mitad del envío el broker lo reentrega a otra réplica.
- `publicar_lote` usa un canal aparte en modo transacción: un fsync por lote y no por mensaje
  (17 ms por mensaje con confirmación individual, ~0,5 ms en lote). Confirmaciones y
  transacciones no pueden convivir en un mismo canal.
- La DLQ es una segunda cola (`<cola>.dlq`) a la que se publica antes de confirmar el original.
- `pika.BlockingConnection` no es seguro entre hilos: un cerrojo serializa el uso (la API
  atiende en un pool de hilos). Si la conexión cae se reabre una vez antes de propagar el error.
"""

from __future__ import annotations

import contextlib
import json
import threading
from collections.abc import Callable, Sequence
from typing import Any, TypeVar
from uuid import UUID

import pika
from pika.exceptions import AMQPError

from domain.mensaje import MensajeCampana

T = TypeVar("T")
SUFIJO_DLQ = ".dlq"
PERSISTENTE = 2


def serializar(mensaje: MensajeCampana) -> bytes:
    return json.dumps(
        {
            "campana_id": str(mensaje.campana_id),
            "productor_id": mensaje.productor_id,
            "correo": mensaje.correo,
            "cuerpo": mensaje.cuerpo,
            "trace_id": mensaje.trace_id,
            "intentos": mensaje.intentos,
            "encolado_en": mensaje.encolado_en,
        }
    ).encode()


def deserializar(cuerpo: bytes) -> MensajeCampana:
    datos = json.loads(cuerpo)
    datos["campana_id"] = UUID(datos["campana_id"])
    return MensajeCampana(**datos)


def _clave(mensaje: MensajeCampana) -> str:
    return f"{mensaje.campana_id}:{mensaje.productor_id}"


def _conexion_pika(url: str) -> Any:
    return pika.BlockingConnection(pika.URLParameters(url))


class ColaRabbitMQ:
    def __init__(
        self, url: str, *, abrir_conexion: Callable[[], Any] | None = None
    ) -> None:
        self._abrir = abrir_conexion or (lambda: _conexion_pika(url))
        self._cerrojo = threading.RLock()
        self._conexion: Any = None
        self._canal: Any = None
        self._declaradas: set[str] = set()
        self._pendientes: dict[str, int] = {}  # clave del mensaje -> delivery_tag sin confirmar

    # -- puerto ColaMensajes -------------------------------------------------------------

    def publicar(self, cola: str, mensaje: MensajeCampana) -> None:
        self._ejecutar(lambda canal: self._publicar(canal, cola, mensaje))

    def publicar_lote(self, cola: str, mensajes: Sequence[MensajeCampana]) -> None:
        if mensajes:
            self._ejecutar(lambda canal: self._publicar_lote(canal, cola, mensajes))

    def consumir(self, cola: str) -> MensajeCampana | None:
        return self._ejecutar(lambda canal: self._consumir(canal, cola))

    def ack(self, cola: str, mensaje: MensajeCampana) -> None:  # pylint: disable=unused-argument
        self._ejecutar(lambda canal: self._confirmar(canal, mensaje))

    def enviar_a_dlq(self, cola: str, mensaje: MensajeCampana) -> None:
        def operacion(canal: Any) -> None:
            self._publicar(canal, cola + SUFIJO_DLQ, mensaje)
            self._confirmar(canal, mensaje)

        self._ejecutar(operacion)

    def profundidad(self, cola: str) -> int:
        return self._ejecutar(lambda canal: self._contar(canal, cola))

    # -- extensiones que usan el worker y /metrics ----------------------------------------

    def profundidad_dlq(self, cola: str) -> int:
        return self.profundidad(cola + SUFIJO_DLQ)

    def reencolar(self, cola: str, mensaje: MensajeCampana) -> None:
        mensaje.intentos += 1

        def operacion(canal: Any) -> None:
            self._publicar(canal, cola, mensaje)
            self._confirmar(canal, mensaje)

        self._ejecutar(operacion)

    # -- internos --------------------------------------------------------------------------

    def _declarar(self, canal: Any, cola: str) -> None:
        if cola in self._declaradas:
            return
        canal.queue_declare(queue=cola, durable=True)
        self._declaradas.add(cola)
        if not cola.endswith(SUFIJO_DLQ):  # la DLQ existe desde el principio, aunque esté vacía
            self._declarar(canal, cola + SUFIJO_DLQ)

    def _publicar(self, canal: Any, cola: str, mensaje: MensajeCampana) -> None:
        self._declarar(canal, cola)
        self._publicar_en(canal, cola, mensaje)

    @staticmethod
    def _publicar_en(canal: Any, cola: str, mensaje: MensajeCampana) -> None:
        canal.basic_publish(
            exchange="",
            routing_key=cola,
            body=serializar(mensaje),
            properties=pika.BasicProperties(
                delivery_mode=PERSISTENTE, content_type="application/json"
            ),
        )

    def _publicar_lote(
        self, canal: Any, cola: str, mensajes: Sequence[MensajeCampana]
    ) -> None:
        self._declarar(canal, cola)
        transaccion = self._conexion.channel()  # canal aparte: ver la nota del módulo
        try:
            transaccion.tx_select()
            for mensaje in mensajes:
                self._publicar_en(transaccion, cola, mensaje)
            transaccion.tx_commit()  # se publica el lote completo o ninguno
        finally:
            with contextlib.suppress(AMQPError):
                transaccion.close()

    def _consumir(self, canal: Any, cola: str) -> MensajeCampana | None:
        self._declarar(canal, cola)
        entrega, _propiedades, cuerpo = canal.basic_get(queue=cola, auto_ack=False)
        if entrega is None:
            return None
        mensaje = deserializar(cuerpo)
        self._pendientes[_clave(mensaje)] = entrega.delivery_tag
        return mensaje

    def _confirmar(self, canal: Any, mensaje: MensajeCampana) -> None:
        etiqueta = self._pendientes.pop(_clave(mensaje), None)
        if etiqueta is not None:  # un segundo ack del mismo mensaje no hace nada
            canal.basic_ack(delivery_tag=etiqueta)

    def _contar(self, canal: Any, cola: str) -> int:
        respuesta = canal.queue_declare(queue=cola, durable=True)
        self._declaradas.add(cola)
        return int(respuesta.method.message_count)

    def _ejecutar(self, operacion: Callable[[Any], T]) -> T:
        with self._cerrojo:
            try:
                return operacion(self._obtener_canal())
            except AMQPError:
                # Conexión caída: las etiquetas de entrega ya no valen y el broker reentrega.
                self._reiniciar()
                return operacion(self._obtener_canal())

    def _obtener_canal(self) -> Any:
        if self._canal is None:
            self._conexion = self._abrir()
            self._canal = self._conexion.channel()
            self._canal.confirm_delivery()  # publicar espera a que el broker lo encole
        return self._canal

    def _reiniciar(self) -> None:
        if self._conexion is not None:
            with contextlib.suppress(AMQPError):  # puede estar ya cerrada
                self._conexion.close()
        self._conexion = None
        self._canal = None
        self._declaradas.clear()
        self._pendientes.clear()
