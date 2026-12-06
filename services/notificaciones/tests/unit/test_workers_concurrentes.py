"""Varios workers sobre la misma campaña y un repositorio que devuelve copias, como una BD."""

from __future__ import annotations

import copy
import threading
import time
from uuid import UUID

from application.casos_uso import CrearCampana
from domain.campana import Campana, CriteriosSegmentacion, EstadoCampana
from infrastructure.cola_memoria import ColaEnMemoria
from infrastructure.config import Config
from infrastructure.padron_memoria import PadronEnMemoria, ProductorMemoria
from infrastructure.repositorio_memoria import RepositorioCampanasEnMemoria
from infrastructure.smtp_memoria import SmtpEnMemoria
from worker import WorkerNotificaciones


class RepositorioConCopias(RepositorioCampanasEnMemoria):
    """`obtener` devuelve una copia (como una BD): modificarla no cambia lo guardado."""

    def obtener(self, campana_id: UUID) -> Campana:
        return copy.deepcopy(super().obtener(campana_id))


class SmtpLento(SmtpEnMemoria):
    def enviar(self, *, destinatario: str, asunto: str, cuerpo: str) -> None:
        time.sleep(0.001)  # fuerza el solapamiento entre workers
        super().enviar(destinatario=destinatario, asunto=asunto, cuerpo=cuerpo)


def _config() -> Config:
    return Config(
        service_name="notificaciones",
        version="0.1.0",
        nodo="norte",
        rabbitmq_url="amqp://guest:guest@localhost:5672/",
        smtp_host="mailpit",
        smtp_port=1025,
        padron_url="http://padron:8081",
    )


def test_cuatro_workers_en_paralelo_cuentan_todos_los_envios_sin_perder_ninguno() -> None:
    padron = PadronEnMemoria(
        [ProductorMemoria(str(i), "fresa", "PUNO", f"{i}@x.com") for i in range(80)]
    )
    cola, repo, smtp = ColaEnMemoria(), RepositorioConCopias(), SmtpLento()
    campana = CrearCampana(padron, cola, repo).ejecutar(
        nombre="Demo",
        plantilla="hola",
        criterios=CriteriosSegmentacion(cultivo="fresa", regiones=("PUNO",)),
        trace_id="t",
    )
    workers = [
        WorkerNotificaciones(_config(), cola=cola, repositorio=repo, correo=smtp)
        for _ in range(4)
    ]

    hilos = [threading.Thread(target=w.drenar) for w in workers]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()

    final = repo.obtener(campana.id)
    assert len(smtp.enviados) == 80
    assert final.enviados == 80, "se perdieron contadores por escrituras concurrentes"
    assert final.estado is EstadoCampana.COMPLETADA


class RepositorioContador(RepositorioCampanasEnMemoria):
    def __init__(self) -> None:
        super().__init__()
        self.modificaciones = 0

    def modificar(self, campana_id, cambio):  # type: ignore[no-untyped-def]
        self.modificaciones += 1
        return super().modificar(campana_id, cambio)


def test_cada_mensaje_cuesta_una_sola_escritura_mas_el_inicio_de_la_campana() -> None:
    """Cada escritura en la base cuesta decenas de ms: no se paga una más por mensaje."""
    padron = PadronEnMemoria(
        [ProductorMemoria(str(i), "fresa", "PUNO", f"{i}@x.com") for i in range(10)]
    )
    cola, repo = ColaEnMemoria(), RepositorioContador()
    CrearCampana(padron, cola, repo).ejecutar(
        nombre="Demo",
        plantilla="hola",
        criterios=CriteriosSegmentacion(cultivo="fresa", regiones=("PUNO",)),
        trace_id="t",
    )

    WorkerNotificaciones(_config(), cola=cola, repositorio=repo, correo=SmtpEnMemoria()).drenar()

    assert repo.modificaciones == 1 + 10  # iniciar la campaña una vez + contar cada envío
