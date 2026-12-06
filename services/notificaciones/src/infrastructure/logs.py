# TODO(EVT-05): mover a chassis/libs/python.
"""Logs en una línea JSON a stdout con los 7 campos del estándar de logs del chasis."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import TextIO

from infrastructure.config import Config
from infrastructure.trazabilidad import nuevo_trace_id

_NIVELES = {"WARNING": "WARN", "CRITICAL": "ERROR"}


class FormatoJson(logging.Formatter):
    def __init__(self, config: Config) -> None:
        super().__init__()
        self._config = config

    def format(self, record: logging.LogRecord) -> str:
        momento = datetime.fromtimestamp(record.created, tz=UTC)
        return json.dumps(
            {
                "timestamp": momento.strftime("%Y-%m-%dT%H:%M:%S.") + f"{momento:%f}"[:3] + "Z",
                "level": _NIVELES.get(record.levelname, record.levelname),
                "service": self._config.service_name,
                "version": self._config.version,
                "node": self._config.nodo,
                # Un evento sin petición ni mensaje (p. ej. el arranque) recibe una traza propia.
                "trace_id": getattr(record, "trace_id", None) or nuevo_trace_id(),
                "message": record.getMessage(),
            },
            ensure_ascii=False,
        )


def configurar_logs(config: Config, nombre: str, flujo: TextIO | None = None) -> logging.Logger:
    manejador = logging.StreamHandler(flujo or sys.stdout)
    manejador.setFormatter(FormatoJson(config))
    log = logging.getLogger(nombre)
    log.handlers[:] = [manejador]
    log.setLevel(logging.INFO)
    log.propagate = False
    return log
