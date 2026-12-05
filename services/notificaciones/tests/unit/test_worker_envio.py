from __future__ import annotations

from application.casos_uso import COLA_ENVIOS, CrearCampana
from domain.campana import CriteriosSegmentacion, EstadoCampana
from infrastructure.cola_memoria import ColaEnMemoria
from infrastructure.config import Config
from infrastructure.padron_memoria import PadronEnMemoria, ProductorMemoria
from infrastructure.repositorio_memoria import RepositorioCampanasEnMemoria
from infrastructure.smtp_memoria import SmtpEnMemoria
from worker import WorkerNotificaciones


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


def test_worker_envia_y_completa_campana() -> None:
    padron = PadronEnMemoria(
        [
            ProductorMemoria("1", "fresa", "LA LIBERTAD", "a@x.com"),
            ProductorMemoria("2", "fresa", "LA LIBERTAD", "b@x.com"),
        ]
    )
    cola = ColaEnMemoria()
    repo = RepositorioCampanasEnMemoria()
    smtp = SmtpEnMemoria()

    campana = CrearCampana(padron, cola, repo).ejecutar(
        nombre="Demo",
        plantilla="hola",
        criterios=CriteriosSegmentacion(cultivo="fresa", regiones=("LA LIBERTAD",)),
        trace_id="t",
    )
    assert cola.profundidad(COLA_ENVIOS) == 2

    worker = WorkerNotificaciones(
        _config(), cola=cola, repositorio=repo, correo=smtp
    )
    assert worker.drenar() == 2

    actualizada = repo.obtener(campana.id)
    assert actualizada.estado is EstadoCampana.COMPLETADA
    assert actualizada.enviados == 2
    assert actualizada.fallidos == 0
    assert len(smtp.enviados) == 2
    assert cola.profundidad(COLA_ENVIOS) == 0


def test_worker_reintenta_y_manda_a_dlq() -> None:
    padron = PadronEnMemoria(
        [ProductorMemoria("1", "fresa", "AREQUIPA", "fallo@x.com")]
    )
    cola = ColaEnMemoria()
    repo = RepositorioCampanasEnMemoria()
    smtp = SmtpEnMemoria(fallar_para={"fallo@x.com"})

    campana = CrearCampana(padron, cola, repo).ejecutar(
        nombre="Demo",
        plantilla="hola",
        criterios=CriteriosSegmentacion(cultivo="fresa", regiones=("AREQUIPA",)),
        trace_id="t",
    )

    worker = WorkerNotificaciones(
        _config(), cola=cola, repositorio=repo, correo=smtp, max_intentos=3
    )
    # 2 reintentos + 1 DLQ
    assert worker.drenar() == 3

    actualizada = repo.obtener(campana.id)
    assert actualizada.fallidos == 1
    assert actualizada.estado is EstadoCampana.FALLIDA
    assert cola.profundidad_dlq(COLA_ENVIOS) == 1
