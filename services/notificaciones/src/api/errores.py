from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from domain.errores import (
    CampanaInvalida,
    CampanaNoEncontrada,
    NoImplementado,
    PadronNoDisponible,
    TransicionInvalida,
)

MEDIA_TYPE = "application/problem+json"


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
    @app.exception_handler(NoImplementado)
    async def _no_implementado(request: Request, exc: NoImplementado) -> JSONResponse:
        return problema(request, 501, "No implementado", str(exc))

    @app.exception_handler(PadronNoDisponible)
    async def _padron_no_disponible(request: Request, exc: PadronNoDisponible) -> JSONResponse:
        return problema(request, 503, "Padrón no disponible", str(exc))

    @app.exception_handler(CampanaNoEncontrada)
    async def _no_encontrada(request: Request, exc: CampanaNoEncontrada) -> JSONResponse:
        return problema(request, 404, "Campaña no encontrada", str(exc))

    @app.exception_handler(CampanaInvalida)
    async def _invalida(request: Request, exc: CampanaInvalida) -> JSONResponse:
        return problema(request, 422, "Campaña inválida", str(exc))

    @app.exception_handler(TransicionInvalida)
    async def _transicion(request: Request, exc: TransicionInvalida) -> JSONResponse:
        return problema(request, 409, "Transición inválida", str(exc))

    @app.exception_handler(RequestValidationError)
    async def _validacion(request: Request, exc: RequestValidationError) -> JSONResponse:
        errores = [
            {"campo": ".".join(str(p) for p in e["loc"]), "mensaje": e["msg"]} for e in exc.errors()
        ]
        return problema(
            request, 422, "Solicitud inválida", "Revise los campos enviados", errors=errores
        )
