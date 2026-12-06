"""EVT-18: el worker registra el tiempo de entrega de cada mensaje (SLO 4: 99 % en < 60 s)."""

from __future__ import annotations

import time
from uuid import uuid4

from fastapi.testclient import TestClient

from application.casos_uso import COLA_ENVIOS, CrearCampana
from domain.campana import CriteriosSegmentacion
from domain.mensaje import MensajeCampana
from infrastructure.cola_memoria import ColaEnMemoria
from infrastructure.config import Config
from infrastructure.padron_memoria import PadronEnMemoria, ProductorMemoria
from infrastructure.repositorio_memoria import RepositorioCampanasEnMemoria
from infrastructure.sli import SliEntrega
from infrastructure.smtp_memoria import SmtpEnMemoria
from main import crear_app
from worker import WorkerNotificaciones

ENVIADO = 'service="notificaciones",resultado="enviado"'
FALLIDO = 'service="notificaciones",resultado="fallido"'
NOMBRE = "notificaciones_entrega_segundos"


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


def _campana(correo: str, cola: ColaEnMemoria, repo: RepositorioCampanasEnMemoria):
    padron = PadronEnMemoria([ProductorMemoria("1", "fresa", "PUNO", correo)])
    return CrearCampana(padron, cola, repo).ejecutar(
        nombre="Demo",
        plantilla="hola",
        criterios=CriteriosSegmentacion(cultivo="fresa", regiones=("PUNO",)),
        trace_id="t",
    )


def test_el_mensaje_guarda_el_instante_en_que_se_encola() -> None:
    antes = time.time()
    mensaje = MensajeCampana(uuid4(), "P1", "a@x.com", "hola")

    assert antes <= mensaje.encolado_en <= time.time()


def test_entrega_exitosa_registra_los_segundos_desde_el_encolado() -> None:
    cola, repo, sli = ColaEnMemoria(), RepositorioCampanasEnMemoria(), SliEntrega("notificaciones")
    _campana("a@x.com", cola, repo)
    mensaje = cola.consumir(COLA_ENVIOS)
    assert mensaje is not None
    mensaje.encolado_en = 100.0
    cola.reencolar(COLA_ENVIOS, mensaje)  # vuelve a la cola con su instante original
    worker = WorkerNotificaciones(
        _config(), cola=cola, repositorio=repo, correo=SmtpEnMemoria(), sli=sli,
        reloj=lambda: 107.5,
    )

    worker.drenar()

    texto = sli.exponer({}, {})
    assert f"{NOMBRE}_count{{{ENVIADO}}} 1" in texto
    assert f"{NOMBRE}_sum{{{ENVIADO}}} 7.5" in texto
    assert f"{NOMBRE}_count{{{FALLIDO}}} 0" in texto


def test_los_reintentos_no_registran_hasta_el_resultado_final() -> None:
    cola, repo, sli = ColaEnMemoria(), RepositorioCampanasEnMemoria(), SliEntrega("notificaciones")
    _campana("fallo@x.com", cola, repo)
    worker = WorkerNotificaciones(
        _config(), cola=cola, repositorio=repo,
        correo=SmtpEnMemoria(fallar_para={"fallo@x.com"}), sli=sli, max_intentos=3,
    )

    worker.drenar()  # 2 reintentos y 1 envío a la DLQ

    texto = sli.exponer({}, {})
    assert f"{NOMBRE}_count{{{FALLIDO}}} 1" in texto
    assert f"{NOMBRE}_count{{{ENVIADO}}} 0" in texto


def test_el_tiempo_de_un_mensaje_reintentado_cuenta_desde_el_primer_encolado() -> None:
    cola, repo, sli = ColaEnMemoria(), RepositorioCampanasEnMemoria(), SliEntrega("notificaciones")
    _campana("a@x.com", cola, repo)
    mensaje = cola.consumir(COLA_ENVIOS)
    assert mensaje is not None
    mensaje.encolado_en = 50.0
    cola.reencolar(COLA_ENVIOS, mensaje)  # simula un reintento previo
    worker = WorkerNotificaciones(
        _config(), cola=cola, repositorio=repo, correo=SmtpEnMemoria(), sli=sli,
        reloj=lambda: 80.0,
    )

    worker.drenar()

    assert f"{NOMBRE}_sum{{{ENVIADO}}} 30.0" in sli.exponer({}, {})


def test_sin_sli_el_worker_sigue_funcionando() -> None:
    cola, repo = ColaEnMemoria(), RepositorioCampanasEnMemoria()
    _campana("a@x.com", cola, repo)

    assert WorkerNotificaciones(_config(), cola=cola, repositorio=repo).drenar() == 1


def test_api_y_worker_comparten_el_sli_y_metrics_lo_expone(cuerpo_fresas: dict) -> None:
    cola, repo, sli = ColaEnMemoria(), RepositorioCampanasEnMemoria(), SliEntrega("notificaciones")
    cliente = TestClient(crear_app(cola=cola, repositorio=repo, sli=sli))
    cliente.post("/api/v1/campanas", json=cuerpo_fresas)
    worker = WorkerNotificaciones(
        _config(), cola=cola, repositorio=repo, correo=SmtpEnMemoria(), sli=sli
    )

    assert worker.drenar() == 100

    texto = cliente.get("/metrics").text
    assert f"{NOMBRE}_count{{{ENVIADO}}} 100" in texto
    assert f'{NOMBRE}_bucket{{{ENVIADO},le="60.0"}} 100' in texto
    cola_etiquetas = 'service="notificaciones",cola="notificaciones.envio"'
    assert f"notificaciones_cola_profundidad{{{cola_etiquetas}}} 0" in texto
