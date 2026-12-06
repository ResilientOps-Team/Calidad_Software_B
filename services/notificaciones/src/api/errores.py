from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

MEDIA_TYPE = "application/problem+json"


class FuncionalidadPendiente(Exception):
    """La operación está en el contrato pero su tarea aún no se implementa (responde 501)."""

    def __init__(self, tarea: str) -> None:
        super().__init__(f"Esta operación se implementa en {tarea}")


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
    @app.exception_handler(FuncionalidadPendiente)
    async def _pendiente(request: Request, exc: FuncionalidadPendiente) -> JSONResponse:
        return problema(request, 501, "No implementado", str(exc))

    @app.exception_handler(RequestValidationError)
    async def _validacion(request: Request, exc: RequestValidationError) -> JSONResponse:
        errores = [
            {
                "campo": ".".join(str(p) for p in e["loc"]),
                "mensaje": str(e["msg"]).removeprefix("Value error, "),
            }
            for e in exc.errors()
        ]
        return problema(
            request, 422, "Solicitud inválida", "Revise los campos enviados", errors=errores
        )

    @app.exception_handler(HTTPException)
    async def _http(request: Request, exc: HTTPException) -> JSONResponse:
        # Rutas inexistentes (404) y métodos no permitidos (405) también con Problem Details.
        return problema(request, exc.status_code, str(exc.detail), str(exc.detail))
