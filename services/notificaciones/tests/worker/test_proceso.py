from __future__ import annotations

import asyncio
import io
import json
import signal

import pytest

from infrastructure.config import Config
from infrastructure.logs import configurar_logs
from worker import proceso


def lineas(flujo: io.StringIO) -> list[dict[str, str]]:
    return [json.loads(linea) for linea in flujo.getvalue().splitlines()]


async def correr_y_detener(config: Config, flujo: io.StringIO) -> None:
    detener = asyncio.Event()
    log = configurar_logs(config, "w", flujo)
    tarea = asyncio.create_task(proceso.ejecutar(config, detener, log))
    await asyncio.sleep(0)
    assert not tarea.done()  # sigue vivo hasta que lo detienen
    detener.set()
    await asyncio.wait_for(tarea, timeout=2)


def test_arranca_y_se_detiene_con_logs_json() -> None:
    flujo = io.StringIO()

    asyncio.run(correr_y_detener(Config(service_name="notificaciones-worker", nodo="norte"), flujo))

    inicio, fin = lineas(flujo)
    assert inicio["message"] == "worker iniciado en el nodo norte"
    assert fin["message"] == "worker detenido"
    assert inicio["service"] == "notificaciones-worker"
    assert inicio["trace_id"] == fin["trace_id"]


def test_instalar_senales_activa_detener() -> None:
    async def escenario() -> bool:
        detener = asyncio.Event()
        proceso.instalar_senales(detener)
        signal.raise_signal(signal.SIGINT)
        await asyncio.wait_for(detener.wait(), timeout=2)
        return detener.is_set()

    try:
        assert asyncio.run(escenario())
    finally:
        signal.signal(signal.SIGINT, signal.default_int_handler)
        signal.signal(signal.SIGTERM, signal.SIG_DFL)


def test_main_lee_la_configuracion_y_corre(monkeypatch: pytest.MonkeyPatch) -> None:
    recibido: dict[str, object] = {}

    async def principal_falso(config: Config, log: object) -> None:
        recibido["config"] = config

    monkeypatch.setenv("ATED_SERVICE_NAME", "notificaciones-worker")
    monkeypatch.setattr(proceso, "_principal", principal_falso)

    assert proceso.main() == 0
    assert isinstance(recibido["config"], Config)
    assert recibido["config"].service_name == "notificaciones-worker"
