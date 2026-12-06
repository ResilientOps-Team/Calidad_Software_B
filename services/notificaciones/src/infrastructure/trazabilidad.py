# TODO(EVT-05): mover a chassis/libs/python (hoy es igual a la de eventos-trazabilidad).
from __future__ import annotations

import re
import secrets

_TRACEPARENT = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")


def extraer_trace_id(traceparent: str | None) -> str | None:
    if not traceparent:
        return None
    coincidencia = _TRACEPARENT.match(traceparent.strip().lower())
    if coincidencia is None or coincidencia.group(1) == "0" * 32:
        return None
    return coincidencia.group(1)


def nuevo_trace_id() -> str:
    return secrets.token_hex(16)


def traceparent(trace_id: str) -> str:
    """Cabecera W3C con el `trace_id` dado y un `span_id` nuevo."""
    return f"00-{trace_id}-{secrets.token_hex(8)}-01"
