# TODO(EVT-05): mover a chassis/libs/python.
from __future__ import annotations

import re
import secrets
from collections.abc import Awaitable, Callable

from fastapi import Request, Response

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


async def middleware_traceparent(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    trace_id = extraer_trace_id(request.headers.get("traceparent")) or nuevo_trace_id()
    request.state.trace_id = trace_id
    respuesta = await call_next(request)
    respuesta.headers["traceparent"] = f"00-{trace_id}-{secrets.token_hex(8)}-01"
    return respuesta
