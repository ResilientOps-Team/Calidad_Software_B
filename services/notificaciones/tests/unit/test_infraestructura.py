from __future__ import annotations

import io
import json
import logging
import re

import pytest

from infrastructure.config import Config
from infrastructure.logs import configurar_logs
from infrastructure.trazabilidad import extraer_trace_id, nuevo_trace_id, traceparent

TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"


class TestConfig:
    def test_valores_por_defecto_sin_credenciales(self, monkeypatch: pytest.MonkeyPatch) -> None:
        for variable in ("ATED_SERVICE_NAME", "ATED_RABBITMQ_URL", "ATED_SMTP_PORT", "ATED_NODO"):
            monkeypatch.delenv(variable, raising=False)

        config = Config.desde_entorno()

        assert config.service_name == "notificaciones"
        assert config.smtp_port == 1025
        assert "@" not in config.rabbitmq_url

    def test_lee_las_variables_ated(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ATED_SERVICE_NAME", "notificaciones-worker")
        monkeypatch.setenv("ATED_NODO", "norte")
        monkeypatch.setenv("ATED_RABBITMQ_URL", "amqp://u:p@rabbitmq:5672/")
        monkeypatch.setenv("ATED_SMTP_HOST", "mailpit")
        monkeypatch.setenv("ATED_SMTP_PORT", "2525")
        monkeypatch.setenv("ATED_PADRON_URL", "http://padron-ciudadano:8081")

        config = Config.desde_entorno()

        assert config == Config(
            service_name="notificaciones-worker",
            version=config.version,
            nodo="norte",
            rabbitmq_url="amqp://u:p@rabbitmq:5672/",
            smtp_host="mailpit",
            smtp_port=2525,
            padron_url="http://padron-ciudadano:8081",
        )


class TestTrazabilidad:
    def test_extrae_el_trace_id(self) -> None:
        assert extraer_trace_id(f"00-{TRACE.upper()}-00f067aa0ba902b7-01") == TRACE

    @pytest.mark.parametrize("valor", [None, "", "basura", f"00-{'0' * 32}-00f067aa0ba902b7-01"])
    def test_rechaza_valores_invalidos(self, valor: str | None) -> None:
        assert extraer_trace_id(valor) is None

    def test_genera_trazas_validas(self) -> None:
        trace_id = nuevo_trace_id()

        assert re.fullmatch(r"[0-9a-f]{32}", trace_id)
        assert extraer_trace_id(traceparent(trace_id)) == trace_id


class TestLogs:
    def leer(self, nivel: int, trace_id: str | None = None) -> dict[str, str]:
        flujo = io.StringIO()
        log = configurar_logs(Config(nodo="sur"), "prueba", flujo)
        extra = {"trace_id": trace_id} if trace_id else None
        log.log(nivel, "campaña %s creada", "fresa", extra=extra)
        linea = flujo.getvalue()
        assert linea.count("\n") == 1  # una línea por evento
        resultado: dict[str, str] = json.loads(linea)
        return resultado

    def test_siete_campos_del_estandar(self) -> None:
        linea = self.leer(logging.INFO, TRACE)

        assert linea == {
            "timestamp": linea["timestamp"],
            "level": "INFO",
            "service": "notificaciones",
            "version": "0.1.0",
            "node": "sur",
            "trace_id": TRACE,
            "message": "campaña fresa creada",
        }
        assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", linea["timestamp"])

    @pytest.mark.parametrize(
        ("nivel", "esperado"),
        [(logging.WARNING, "WARN"), (logging.CRITICAL, "ERROR"), (logging.ERROR, "ERROR")],
    )
    def test_niveles_del_estandar(self, nivel: int, esperado: str) -> None:
        assert self.leer(nivel)["level"] == esperado

    def test_sin_traza_genera_una(self) -> None:
        assert re.fullmatch(r"[0-9a-f]{32}", self.leer(logging.INFO)["trace_id"])
