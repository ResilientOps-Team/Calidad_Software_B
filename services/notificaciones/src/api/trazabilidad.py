from __future__ import annotations

from collections.abc import Awaitable, Callable

from fastapi import Request, Response

from infrastructure.trazabilidad import extraer_trace_id, nuevo_trace_id, traceparent


async def middleware_traceparent(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    trace_id = extraer_trace_id(request.headers.get("traceparent")) or nuevo_trace_id()
    request.state.trace_id = trace_id
    respuesta = await call_next(request)
    respuesta.headers["traceparent"] = traceparent(trace_id)
    return respuesta
