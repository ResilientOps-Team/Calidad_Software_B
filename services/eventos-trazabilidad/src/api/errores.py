from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from domain.errores import EventoInvalido, EventoNoEncontrado

MEDIA_TYPE = "application/problem+json"


class NoListo(Exception):
    """Una dependencia (la base de datos o el broker) no responde: `/ready` devuelve 503."""


def problema(request: Request, status: int, title: str, detail: str, **extra: Any) -> JSONResponse:
    cuerpo = {
        "type": "about:blank",
        "title": title,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
        "trace_id": getattr(request.state, "trace_id", None),
        **extra,
    }
    return JSONResponse(cuerpo, status_code=status, media_type=MEDIA_TYPE)


def registrar_manejadores(app: FastAPI) -> None:
    @app.exception_handler(EventoNoEncontrado)
    async def _no_encontrado(request: Request, exc: EventoNoEncontrado) -> JSONResponse:
        return problema(request, 404, "Evento no encontrado", str(exc))

    @app.exception_handler(EventoInvalido)
    async def _invalido(request: Request, exc: EventoInvalido) -> JSONResponse:
        return problema(request, 422, "Evento inválido", str(exc))

    @app.exception_handler(NoListo)
    async def _no_listo(request: Request, exc: NoListo) -> JSONResponse:
        return problema(request, 503, "Servicio no disponible", str(exc))

    @app.exception_handler(RequestValidationError)
    async def _validacion(request: Request, exc: RequestValidationError) -> JSONResponse:
        errores = [
            {"campo": ".".join(str(p) for p in e["loc"]), "mensaje": e["msg"]} for e in exc.errors()
        ]
        return problema(
            request, 422, "Solicitud inválida", "Revise los campos enviados", errors=errores
        )
