"""Logs en una línea JSON a stdout con los 7 campos del estándar de logs del chasis."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import TextIO

from ated_chasis.config import IdentidadServicio
from ated_chasis.traza import nuevo_id, traza_actual

_NIVELES = {"WARNING": "WARN", "CRITICAL": "ERROR"}


class FormatoJson(logging.Formatter):
    """Formatea cada registro como una línea JSON.

    El `trace_id` sale, en este orden, de `extra={"trace_id": ...}`, de la petición en curso o,
    si no hay ninguna (arranque, apagado, tareas propias), de una traza nueva.

    Las excepciones se registran solo con su tipo: su texto puede traer datos de la petición.
    """

    def __init__(self, identidad: IdentidadServicio) -> None:
        super().__init__()
        self._identidad = identidad

    def format(self, record: logging.LogRecord) -> str:
        momento = datetime.fromtimestamp(record.created, tz=UTC)
        actual = traza_actual()
        trace_id = (
            getattr(record, "trace_id", None)
            or (actual.trace_id if actual else None)
            or nuevo_id(16)
        )
        mensaje = record.getMessage()
        if record.exc_info and record.exc_info[0] is not None:
            mensaje = f"{mensaje} ({record.exc_info[0].__name__})"
        return json.dumps(
            {
                "timestamp": momento.strftime("%Y-%m-%dT%H:%M:%S.")
                + f"{momento.microsecond // 1000:03d}Z",
                "level": _NIVELES.get(record.levelname, record.levelname),
                "service": self._identidad.servicio,
                "version": self._identidad.version,
                "node": self._identidad.nodo,
                "trace_id": trace_id,
                "message": mensaje,
            },
            # ASCII para que ninguna consola o redirección falle por la codificación.
            ensure_ascii=True,
        )


class _SalidaEstandar(logging.StreamHandler[TextIO]):
    """Escribe en el `sys.stdout` vigente, aunque se reemplace después (pytest, por ejemplo)."""

    def emit(self, record: logging.LogRecord) -> None:
        self.stream = sys.stdout
        super().emit(record)


def configurar_logs(
    identidad: IdentidadServicio, flujo: TextIO | None = None, nivel: int = logging.INFO
) -> logging.Logger:
    """Envía todos los logs del proceso (incluidos los de uvicorn) a `flujo` en JSON.

    Desactiva el log de acceso de uvicorn: el adaptador registra cada petición con la plantilla
    de la ruta y sin la IP del cliente.
    """
    manejador: logging.Handler = (
        logging.StreamHandler(flujo) if flujo is not None else _SalidaEstandar()
    )
    manejador.setFormatter(FormatoJson(identidad))
    raiz = logging.getLogger()
    raiz.handlers[:] = [manejador]
    raiz.setLevel(nivel)
    for nombre in ("uvicorn", "uvicorn.error"):
        registro = logging.getLogger(nombre)
        registro.handlers.clear()
        registro.propagate = True
    acceso = logging.getLogger("uvicorn.access")
    acceso.handlers.clear()
    acceso.propagate = False
    acceso.disabled = True
    return raiz
