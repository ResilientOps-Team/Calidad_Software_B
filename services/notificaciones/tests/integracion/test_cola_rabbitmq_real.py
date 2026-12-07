"""Cola contra un RabbitMQ real. Se omite si no hay broker.

Arranque uno con `docker run -p 5672:5672 -e RABBITMQ_DEFAULT_USER=ated \
-e RABBITMQ_DEFAULT_PASS=ated-dev rabbitmq:3.13-alpine` o indique otro con ATED_RABBITMQ_TEST_URL.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from uuid import uuid4

import pika
import pytest

from domain.mensaje import MensajeCampana
from infrastructure.cola_rabbitmq import ColaRabbitMQ

URL = os.getenv("ATED_RABBITMQ_TEST_URL", "amqp://ated:ated-dev@localhost:5672/")


def _hay_broker() -> bool:
    try:
        pika.BlockingConnection(pika.URLParameters(URL)).close()
    except Exception:  # noqa: BLE001  cualquier fallo de conexión significa "sin broker"
        return False
    return True


pytestmark = pytest.mark.skipif(not _hay_broker(), reason="no hay RabbitMQ en " + URL)


@pytest.fixture
def nombre() -> Iterator[str]:
    nombre = f"test.{uuid4().hex[:8]}"
    yield nombre
    conexion = pika.BlockingConnection(pika.URLParameters(URL))
    for cola in (nombre, nombre + ".dlq"):
        conexion.channel().queue_delete(cola)
    conexion.close()


def _mensaje(productor: str = "P1") -> MensajeCampana:
    return MensajeCampana(uuid4(), productor, f"{productor}@x.com", "hola", trace_id="t-1")


def test_ida_y_vuelta_conserva_el_mensaje(nombre: str) -> None:
    cola = ColaRabbitMQ(URL)
    enviado = _mensaje()

    cola.publicar(nombre, enviado)

    assert cola.consumir(nombre) == enviado
    assert cola.consumir(nombre) is None


def test_un_mensaje_sin_ack_se_reentrega_si_el_worker_cae(nombre: str) -> None:
    primero = ColaRabbitMQ(URL)
    primero.publicar(nombre, _mensaje())
    assert primero.consumir(nombre) is not None
    assert primero.profundidad(nombre) == 0  # en vuelo: ya no está "lista"

    primero._conexion.close()  # el worker cae sin confirmar  # noqa: SLF001

    segundo = ColaRabbitMQ(URL)
    recibido = segundo.consumir(nombre)
    assert recibido is not None, "el broker debe reentregar lo que no se confirmó"


def test_un_mensaje_con_ack_no_se_reentrega(nombre: str) -> None:
    primero = ColaRabbitMQ(URL)
    primero.publicar(nombre, _mensaje())
    recibido = primero.consumir(nombre)
    assert recibido is not None
    primero.ack(nombre, recibido)
    primero._conexion.close()  # noqa: SLF001

    assert ColaRabbitMQ(URL).consumir(nombre) is None


def test_dlq_recibe_el_mensaje_y_cuenta_en_su_profundidad(nombre: str) -> None:
    cola = ColaRabbitMQ(URL)
    cola.publicar(nombre, _mensaje())
    recibido = cola.consumir(nombre)
    assert recibido is not None

    cola.enviar_a_dlq(nombre, recibido)

    assert cola.profundidad(nombre) == 0
    assert cola.profundidad_dlq(nombre) == 1
    assert ColaRabbitMQ(URL).consumir(nombre + ".dlq") == recibido


def test_reencolar_incrementa_intentos_y_conserva_el_primer_encolado(nombre: str) -> None:
    cola = ColaRabbitMQ(URL)
    original = _mensaje()
    original.encolado_en = 10.0
    cola.publicar(nombre, original)
    recibido = cola.consumir(nombre)
    assert recibido is not None

    cola.reencolar(nombre, recibido)

    de_nuevo = cola.consumir(nombre)
    assert de_nuevo is not None
    assert (de_nuevo.intentos, de_nuevo.encolado_en) == (1, 10.0)


def test_dos_consumidores_se_reparten_los_mensajes_sin_duplicar(nombre: str) -> None:
    productor = ColaRabbitMQ(URL)
    for i in range(20):
        productor.publicar(nombre, _mensaje(f"P{i}"))
    uno, otro = ColaRabbitMQ(URL), ColaRabbitMQ(URL)

    recibidos: list[str] = []
    for consumidor in (uno, otro) * 10:
        mensaje = consumidor.consumir(nombre)
        assert mensaje is not None
        recibidos.append(mensaje.productor_id)
        consumidor.ack(nombre, mensaje)

    assert sorted(recibidos) == sorted(f"P{i}" for i in range(20))
    assert productor.profundidad(nombre) == 0


def test_la_cola_es_durable_y_el_mensaje_persistente(nombre: str) -> None:
    ColaRabbitMQ(URL).publicar(nombre, _mensaje())

    canal = pika.BlockingConnection(pika.URLParameters(URL)).channel()
    canal.queue_declare(queue=nombre, durable=True)  # falla si existía con otros argumentos
    metodo, propiedades, _ = canal.basic_get(nombre, auto_ack=True)
    assert metodo is not None
    assert propiedades.delivery_mode == 2


def test_publicar_lote_entrega_todo_en_orden_y_ya_es_visible_al_volver(nombre: str) -> None:
    cola = ColaRabbitMQ(URL)
    campana = uuid4()
    lote = [MensajeCampana(campana, f"P{i}", f"p{i}@x.com", "hola") for i in range(200)]

    cola.publicar_lote(nombre, lote)

    assert cola.profundidad(nombre) == 200  # la transacción ya se confirmó al volver
    recibidos = [cola.consumir(nombre) for _ in range(200)]
    assert [m.productor_id for m in recibidos if m] == [f"P{i}" for i in range(200)]


def test_publicar_lote_y_publicar_suelto_conviven_en_la_misma_conexion(nombre: str) -> None:
    """El lote usa un canal aparte: en un mismo canal no caben confirmaciones y transacciones."""
    cola = ColaRabbitMQ(URL)

    cola.publicar(nombre, _mensaje("A"))
    cola.publicar_lote(nombre, [_mensaje("B"), _mensaje("C")])
    cola.publicar(nombre, _mensaje("D"))

    assert [cola.consumir(nombre).productor_id for _ in range(4)] == ["A", "B", "C", "D"]  # type: ignore[union-attr]
