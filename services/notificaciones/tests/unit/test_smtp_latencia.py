"""Latencia de envío simulada: sin ella, el SMTP en memoria es instantáneo y más workers no
mostrarían ninguna diferencia en el experimento de escalabilidad (EVT-17)."""

from __future__ import annotations

import pytest

from infrastructure.config import Config
from infrastructure.smtp_memoria import ErrorEnvio, SmtpEnMemoria
from worker import WorkerNotificaciones


def _enviar(smtp: SmtpEnMemoria, destinatario: str = "a@x.com") -> None:
    smtp.enviar(destinatario=destinatario, asunto="asunto", cuerpo="hola")


def test_sin_latencia_no_espera() -> None:
    esperas: list[float] = []

    _enviar(SmtpEnMemoria(dormir=esperas.append))

    assert esperas == []


def test_con_latencia_espera_ese_tiempo_en_cada_envio() -> None:
    esperas: list[float] = []
    smtp = SmtpEnMemoria(latencia=0.05, dormir=esperas.append)

    _enviar(smtp)
    _enviar(smtp)

    assert esperas == [0.05, 0.05]
    assert len(smtp.enviados) == 2


def test_un_envio_fallido_tambien_tarda() -> None:
    esperas: list[float] = []
    smtp = SmtpEnMemoria(fallar_para={"mal@x.com"}, latencia=0.05, dormir=esperas.append)

    with pytest.raises(ErrorEnvio):
        _enviar(smtp, "mal@x.com")

    assert esperas == [0.05]


def test_la_latencia_se_lee_de_la_variable_de_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ATED_SMTP_LATENCIA_MS", "50")

    assert Config.desde_entorno().smtp_latencia_ms == 50


def test_sin_variable_la_latencia_es_cero(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ATED_SMTP_LATENCIA_MS", raising=False)

    assert Config.desde_entorno().smtp_latencia_ms == 0


def test_el_worker_por_defecto_usa_la_latencia_de_la_configuracion() -> None:
    config = Config(
        service_name="notificaciones",
        version="0.1.0",
        nodo="centro",
        rabbitmq_url="amqp://x",
        smtp_host="mailpit",
        smtp_port=1025,
        padron_url="http://padron:8081",
        smtp_latencia_ms=50,
    )

    worker = WorkerNotificaciones(config)

    assert worker.correo.latencia == pytest.approx(0.05)
