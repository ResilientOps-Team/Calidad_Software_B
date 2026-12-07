"""Adaptador RabbitMQ del puerto ColaMensajes, probado contra un canal falso (sin broker)."""

from __future__ import annotations

from collections import defaultdict, deque
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pika.exceptions import AMQPConnectionError

from domain.mensaje import MensajeCampana
from infrastructure.cola_rabbitmq import ColaRabbitMQ, deserializar, serializar

COLA = "notificaciones.envio"


class CanalFalso:
    """Imita lo que usa el adaptador de pika: colas durables, get/ack manual, publish y tx.

    Los canales de una misma conexión comparten el estado del broker (`origen`).
    """

    def __init__(self, origen: CanalFalso | None = None) -> None:
        self.colas: dict[str, deque[bytes]] = origen.colas if origen else defaultdict(deque)
        self.sin_confirmar: dict[int, tuple[str, bytes]] = (
            origen.sin_confirmar if origen else {}
        )
        self.declaradas: list[str] = origen.declaradas if origen else []
        self.publicaciones: list[dict] = origen.publicaciones if origen else []
        self.eventos: list[str] = origen.eventos if origen else []
        self._tag: list[int] = origen._tag if origen else [0]  # noqa: SLF001
        self.confirmaciones = False
        self.en_transaccion = False
        self.cerrado = False
        self._en_espera: list[tuple[str, bytes]] = []

    def confirm_delivery(self) -> None:
        assert not self.en_transaccion, "un canal no puede tener confirmaciones y transacciones"
        self.confirmaciones = True

    def tx_select(self) -> None:
        assert not self.confirmaciones, "un canal no puede tener confirmaciones y transacciones"
        self.en_transaccion = True
        self.eventos.append("tx_select")

    def tx_commit(self) -> None:
        for cola, cuerpo in self._en_espera:
            self.colas[cola].append(cuerpo)
        self._en_espera.clear()
        self.eventos.append("tx_commit")

    def close(self) -> None:
        self.cerrado = True
        self.eventos.append("close")

    def queue_declare(self, queue: str, durable: bool = False, **_: object) -> SimpleNamespace:
        assert durable, "las colas deben ser durables para sobrevivir a un reinicio del broker"
        self.declaradas.append(queue)
        return SimpleNamespace(method=SimpleNamespace(message_count=len(self.colas[queue])))

    def basic_publish(self, exchange: str, routing_key: str, body: bytes, properties: object):
        self.publicaciones.append({"exchange": exchange, "properties": properties})
        if self.en_transaccion:
            self._en_espera.append((routing_key, body))  # invisible hasta el commit
        else:
            self.colas[routing_key].append(body)

    def basic_get(self, queue: str, auto_ack: bool = False):
        assert auto_ack is False, "sin ack manual se perderían mensajes si el worker cae"
        if not self.colas[queue]:
            return None, None, None
        cuerpo = self.colas[queue].popleft()
        self._tag[0] += 1
        self.sin_confirmar[self._tag[0]] = (queue, cuerpo)
        return SimpleNamespace(delivery_tag=self._tag[0]), None, cuerpo

    def basic_ack(self, delivery_tag: int) -> None:
        del self.sin_confirmar[delivery_tag]


class ConexionFalsa:
    def __init__(self, canal: CanalFalso) -> None:
        self._principal = canal
        self._entregado = False
        self.cerrada = False
        self.canales_extra: list[CanalFalso] = []

    def channel(self) -> CanalFalso:
        if not self._entregado:
            self._entregado = True
            return self._principal
        extra = CanalFalso(self._principal)  # canal nuevo con el mismo broker
        self.canales_extra.append(extra)
        return extra

    def close(self) -> None:
        self.cerrada = True


def _mensaje(productor: str = "P1") -> MensajeCampana:
    return MensajeCampana(uuid4(), productor, f"{productor}@x.com", "hola", trace_id="t-1")


@pytest.fixture
def canal() -> CanalFalso:
    return CanalFalso()


@pytest.fixture
def cola(canal: CanalFalso) -> ColaRabbitMQ:
    return ColaRabbitMQ("amqp://x", abrir_conexion=lambda: ConexionFalsa(canal))


def test_el_mensaje_sobrevive_a_la_ida_y_vuelta_por_json() -> None:
    original = _mensaje()
    original.intentos = 2
    original.encolado_en = 123.5

    assert deserializar(serializar(original)) == original


def test_publicar_y_consumir_conserva_el_mensaje_completo(cola: ColaRabbitMQ) -> None:
    enviado = _mensaje()
    enviado.encolado_en = 42.0

    cola.publicar(COLA, enviado)

    assert cola.consumir(COLA) == enviado


def test_consumir_de_una_cola_vacia_devuelve_none(cola: ColaRabbitMQ) -> None:
    assert cola.consumir(COLA) is None


def test_se_consume_en_orden_de_llegada(cola: ColaRabbitMQ) -> None:
    cola.publicar(COLA, _mensaje("A"))
    cola.publicar(COLA, _mensaje("B"))

    assert [cola.consumir(COLA).productor_id, cola.consumir(COLA).productor_id] == ["A", "B"]


def test_publica_persistente_en_la_cola_por_defecto(cola: ColaRabbitMQ, canal: CanalFalso) -> None:
    cola.publicar(COLA, _mensaje())

    publicacion = canal.publicaciones[0]
    assert publicacion["exchange"] == ""
    assert publicacion["properties"].delivery_mode == 2  # sobrevive a un reinicio del broker


def test_la_profundidad_cuenta_los_mensajes_pendientes(cola: ColaRabbitMQ) -> None:
    assert cola.profundidad(COLA) == 0
    cola.publicar(COLA, _mensaje("A"))
    cola.publicar(COLA, _mensaje("B"))

    assert cola.profundidad(COLA) == 2


def test_un_mensaje_sin_ack_sigue_pendiente_en_el_broker(
    cola: ColaRabbitMQ, canal: CanalFalso
) -> None:
    cola.publicar(COLA, _mensaje())
    cola.consumir(COLA)

    assert len(canal.sin_confirmar) == 1


def test_ack_confirma_el_mensaje(cola: ColaRabbitMQ, canal: CanalFalso) -> None:
    cola.publicar(COLA, _mensaje())
    recibido = cola.consumir(COLA)

    cola.ack(COLA, recibido)

    assert canal.sin_confirmar == {}


def test_ack_repetido_no_falla(cola: ColaRabbitMQ) -> None:
    cola.publicar(COLA, _mensaje())
    recibido = cola.consumir(COLA)
    cola.ack(COLA, recibido)

    cola.ack(COLA, recibido)  # no debe lanzar


def test_enviar_a_dlq_mueve_el_mensaje_y_lo_confirma(
    cola: ColaRabbitMQ, canal: CanalFalso
) -> None:
    cola.publicar(COLA, _mensaje())
    recibido = cola.consumir(COLA)

    cola.enviar_a_dlq(COLA, recibido)

    assert canal.sin_confirmar == {}
    assert cola.profundidad(COLA) == 0
    assert cola.profundidad_dlq(COLA) == 1


def test_reencolar_incrementa_intentos_y_conserva_el_primer_encolado(cola: ColaRabbitMQ) -> None:
    original = _mensaje()
    original.encolado_en = 10.0
    cola.publicar(COLA, original)
    recibido = cola.consumir(COLA)

    cola.reencolar(COLA, recibido)

    de_nuevo = cola.consumir(COLA)
    assert de_nuevo.intentos == 1
    assert de_nuevo.encolado_en == 10.0
    assert cola.profundidad(COLA) == 0


def test_declara_cada_cola_una_sola_vez(cola: ColaRabbitMQ, canal: CanalFalso) -> None:
    for _ in range(3):
        cola.publicar(COLA, _mensaje())

    assert canal.declaradas.count(COLA) == 1
    assert canal.declaradas.count(f"{COLA}.dlq") == 1


def test_reconecta_una_vez_si_la_conexion_se_cae(canal: CanalFalso) -> None:
    conexiones: list[ConexionFalsa] = []
    intentos = {"n": 0}

    def abrir() -> ConexionFalsa:
        conexion = ConexionFalsa(canal)
        conexiones.append(conexion)
        return conexion

    cola = ColaRabbitMQ("amqp://x", abrir_conexion=abrir)
    cola.publicar(COLA, _mensaje("A"))
    original = canal.basic_publish

    def publicar_fallando_una_vez(*args, **kwargs):
        intentos["n"] += 1
        if intentos["n"] == 1:
            raise AMQPConnectionError("se cayó")
        return original(*args, **kwargs)

    canal.basic_publish = publicar_fallando_una_vez  # type: ignore[method-assign]

    cola.publicar(COLA, _mensaje("B"))

    assert len(conexiones) == 2
    assert conexiones[0].cerrada
    assert cola.profundidad(COLA) == 2


def test_si_la_reconexion_tambien_falla_propaga_el_error(canal: CanalFalso) -> None:
    def abrir() -> ConexionFalsa:
        raise AMQPConnectionError("broker caído")

    cola = ColaRabbitMQ("amqp://x", abrir_conexion=abrir)

    with pytest.raises(AMQPConnectionError):
        cola.publicar(COLA, _mensaje())


def test_activa_las_confirmaciones_del_editor_para_no_perder_mensajes(
    cola: ColaRabbitMQ, canal: CanalFalso
) -> None:
    cola.publicar(COLA, _mensaje())

    # Sin confirmación, la API respondería "creada" aunque el broker no hubiera encolado aún.
    assert canal.confirmaciones


# -- publicar_lote: una transacción por lote en lugar de una confirmación por mensaje --------------


def _lote(cantidad: int) -> list[MensajeCampana]:
    return [_mensaje(f"P{i}") for i in range(cantidad)]


def test_publicar_lote_entrega_todos_los_mensajes_en_orden(cola: ColaRabbitMQ) -> None:
    cola.publicar_lote(COLA, _lote(5))

    assert cola.profundidad(COLA) == 5
    assert [cola.consumir(COLA).productor_id for _ in range(5)] == [f"P{i}" for i in range(5)]


def test_publicar_lote_usa_una_sola_transaccion(cola: ColaRabbitMQ, canal: CanalFalso) -> None:
    cola.publicar_lote(COLA, _lote(50))

    assert canal.eventos.count("tx_select") == 1
    assert canal.eventos.count("tx_commit") == 1  # un fsync para todo el lote


def test_publicar_lote_usa_un_canal_aparte_y_lo_cierra(
    cola: ColaRabbitMQ, canal: CanalFalso
) -> None:
    cola.publicar_lote(COLA, _lote(3))

    assert canal.confirmaciones  # el canal principal sigue con confirmaciones
    assert not canal.en_transaccion
    assert canal.eventos[-1] == "close"


def test_publicar_lote_publica_persistente(cola: ColaRabbitMQ, canal: CanalFalso) -> None:
    cola.publicar_lote(COLA, _lote(2))

    assert all(p["properties"].delivery_mode == 2 for p in canal.publicaciones)


def test_publicar_lote_declara_la_cola_y_su_dlq(cola: ColaRabbitMQ, canal: CanalFalso) -> None:
    cola.publicar_lote(COLA, _lote(2))

    assert canal.declaradas == [COLA, f"{COLA}.dlq"]


def test_publicar_lote_vacio_no_toca_el_broker(cola: ColaRabbitMQ, canal: CanalFalso) -> None:
    cola.publicar_lote(COLA, [])

    assert canal.eventos == []
    assert canal.declaradas == []


def test_si_el_lote_falla_a_mitad_no_queda_publicado_ni_la_mitad(canal: CanalFalso) -> None:
    conexiones: list[ConexionFalsa] = []

    def abrir() -> ConexionFalsa:
        conexion = ConexionFalsa(CanalFalso(canal) if conexiones else canal)
        conexiones.append(conexion)
        return conexion

    cola = ColaRabbitMQ("amqp://x", abrir_conexion=abrir)
    cola.profundidad(COLA)  # abre la conexión y el canal principal
    fallos = {"pendientes": 1}
    original = CanalFalso.basic_publish

    def publicar_y_romper_una_vez(self, *args, **kwargs):
        if self.en_transaccion and fallos["pendientes"] and len(self._en_espera) == 2:
            fallos["pendientes"] -= 1
            raise AMQPConnectionError("se cayó a mitad del lote")
        return original(self, *args, **kwargs)

    CanalFalso.basic_publish = publicar_y_romper_una_vez  # type: ignore[method-assign]
    try:
        cola.publicar_lote(COLA, _lote(5))
    finally:
        CanalFalso.basic_publish = original  # type: ignore[method-assign]

    assert cola.profundidad(COLA) == 5  # el intento fallido no dejó mensajes sueltos
