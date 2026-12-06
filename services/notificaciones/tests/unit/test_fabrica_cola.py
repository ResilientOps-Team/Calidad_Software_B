from __future__ import annotations

import dataclasses

import pytest

from infrastructure.cola_memoria import ColaEnMemoria
from infrastructure.cola_rabbitmq import ColaRabbitMQ
from infrastructure.config import Config
from infrastructure.fabrica_cola import crear_cola


def _config(**cambios: str) -> Config:
    base = Config(
        service_name="notificaciones",
        version="0.1.0",
        nodo="centro",
        rabbitmq_url="amqp://ated:ated-dev@rabbitmq:5672/",
        smtp_host="mailpit",
        smtp_port=1025,
        padron_url="http://padron:8081",
    )
    return dataclasses.replace(base, **cambios)


def test_por_defecto_la_cola_es_en_memoria() -> None:
    assert isinstance(crear_cola(_config()), ColaEnMemoria)


def test_con_rabbitmq_crea_el_adaptador_sin_conectarse_todavia() -> None:
    assert isinstance(crear_cola(_config(cola="rabbitmq")), ColaRabbitMQ)


def test_una_cola_desconocida_es_un_error_claro() -> None:
    with pytest.raises(ValueError, match="kafka"):
        crear_cola(_config(cola="kafka"))


def test_la_cola_se_elige_por_variable_de_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ATED_COLA", "rabbitmq")

    assert Config.desde_entorno().cola == "rabbitmq"


def test_sin_variable_de_entorno_la_cola_es_memoria(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ATED_COLA", raising=False)

    assert Config.desde_entorno().cola == "memoria"
