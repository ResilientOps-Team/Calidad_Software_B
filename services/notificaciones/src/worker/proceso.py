"""Proceso del worker: `python -m worker` (servicio notificaciones-worker del compose)."""

from __future__ import annotations

import asyncio
import logging
import signal

from infrastructure.config import Config
from infrastructure.logs import configurar_logs
from infrastructure.trazabilidad import nuevo_trace_id


async def ejecutar(config: Config, detener: asyncio.Event, log: logging.Logger) -> None:
    """Corre hasta que se activa `detener` (SIGTERM de Docker o Ctrl+C)."""
    traza = {"trace_id": nuevo_trace_id()}
    log.info("worker iniciado en el nodo %s", config.nodo, extra=traza)
    # TODO(NOT-04): consumir la cola de RabbitMQ, enviar cada correo por SMTP (Mailpit),
    # confirmar con ack y reintentar; tras agotar los reintentos, dead-letter queue.
    await detener.wait()
    log.info("worker detenido", extra=traza)


def instalar_senales(detener: asyncio.Event) -> None:
    """SIGTERM y SIGINT activan `detener` para terminar el trabajo en curso sin perderlo."""
    bucle = asyncio.get_running_loop()
    for senal in (signal.SIGTERM, signal.SIGINT):
        try:
            bucle.add_signal_handler(senal, detener.set)
        except NotImplementedError:  # Windows: el bucle de asyncio no admite señales
            signal.signal(senal, lambda *_: bucle.call_soon_threadsafe(detener.set))


async def _principal(config: Config, log: logging.Logger) -> None:
    detener = asyncio.Event()
    instalar_senales(detener)
    await ejecutar(config, detener, log)


def main() -> int:
    config = Config.desde_entorno()
    asyncio.run(_principal(config, configurar_logs(config, "notificaciones.worker")))
    return 0
