"""Adaptador del chasis para FastAPI: una llamada a `instalar_chasis` y el servicio cumple.

    app = FastAPI()
    chasis = instalar_chasis(app, leer_config("eventos-trazabilidad", "0.1.0", 8083))

Agrega `/health`, `/ready` y `/metrics`; la traza W3C de cada petición; errores RFC 9457 (incluido
el 404 de una ruta inexistente y el 500 de una excepción no controlada); un log JSON por
petición; métricas por plantilla de ruta, y la validación de JWT en las rutas protegidas.
"""

from __future__ import annotations

import logging
import time
from collections.abc import AsyncIterator, Callable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel
from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException
from starlette.routing import BaseRoute, Match
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from ated_chasis.config import Config, ErrorDeConfig
from ated_chasis.log import configurar_logs
from ated_chasis.metricas import TIPO_CONTENIDO_METRICAS, Metricas
from ated_chasis.problema import TIPO_CONTENIDO_PROBLEMA, problema
from ated_chasis.salud import Comprobacion, Disponibilidad, cuerpo_salud, dependencias_caidas
from ated_chasis.seguridad import ROLES, TokenInvalido, Usuario, token_de_cabecera, verificar_jwt
from ated_chasis.traza import restablecer_traza, traza_de_peticion, usar_traza

RUTA_DESCONOCIDA = "desconocida"  # etiqueta `route` de lo que no coincide con ninguna ruta
PREFIJOS_PROTEGIDOS = ("/api/",)

_DETALLES = {
    404: "La ruta no existe.",
    405: "El método no está permitido en esta ruta.",
}


class Salud(BaseModel):
    status: str
    service: str
    version: str
    node: str


class NoAutenticado(Exception):
    """Falta el token o no es válido: 401."""


class AccesoDenegado(Exception):
    """El token es válido pero su rol no puede usar la operación: 403."""


@dataclass
class Chasis:
    config: Config
    metricas: Metricas
    disponibilidad: Disponibilidad
    log: logging.Logger
    prefijos_protegidos: tuple[str, ...]
    comprobaciones: dict[str, Comprobacion] = field(default_factory=dict)

    def usuario(self, autorizacion: str | None) -> Usuario:
        if self.config.jwt_secreto is None:
            raise NoAutenticado("El servicio no tiene configurado ATED_JWT_SECRET")
        try:
            return verificar_jwt(
                token_de_cabecera(autorizacion),
                self.config.jwt_secreto,
                emisor=self.config.jwt_emisor,
            )
        except TokenInvalido as error:
            raise NoAutenticado(str(error)) from error


def instalar_chasis(
    app: FastAPI,
    config: Config,
    *,
    comprobaciones: Mapping[str, Comprobacion] | None = None,
    prefijos_protegidos: tuple[str, ...] = PREFIJOS_PROTEGIDOS,
    configurar_log: bool = True,
) -> Chasis:
    """Instala el chasis en `app`. Llamar una vez, antes de servir peticiones.

    - `comprobaciones`: dependencias que revisa `/ready` (BD, broker…), por nombre.
    - `prefijos_protegidos`: rutas que exigen `Authorization: Bearer <JWT>`. Con prefijos y sin
      `ATED_JWT_SECRET` el servicio no arranca (`ErrorDeConfig`). `()` para un servicio interno.
    - `configurar_log`: envía los logs del proceso a stdout en JSON.
    """
    if prefijos_protegidos and config.jwt_secreto is None:
        raise ErrorDeConfig(
            "Falta ATED_JWT_SECRET: las rutas "
            + ", ".join(f"{p}*" for p in prefijos_protegidos)
            + " exigen JWT (usa prefijos_protegidos=() en un servicio interno)"
        )
    log = (
        configurar_logs(config.identidad) if configurar_log else logging.getLogger()
    )
    chasis = Chasis(
        config=config,
        metricas=Metricas(config.identidad.servicio),
        disponibilidad=Disponibilidad(),
        log=log,
        prefijos_protegidos=prefijos_protegidos,
        comprobaciones=dict(comprobaciones or {}),
    )
    app.state.chasis = chasis
    _registrar_rutas(app, chasis)
    _registrar_manejadores(app)
    _envolver_ciclo_de_vida(app, chasis)
    app.add_middleware(MiddlewareChasis, chasis=chasis, rutas=app.router.routes)
    return chasis


def requiere_rol(*roles: str) -> Callable[[Request], Usuario]:
    """Dependencia de FastAPI: exige un JWT válido y, si se indican, uno de los `roles`.

        @app.post("/api/v1/campanas", dependencies=[Depends(requiere_rol("autoridad"))])
        def crear(usuario: Usuario = Depends(requiere_rol())) -> ...
    """
    desconocidos = set(roles) - set(ROLES)
    if desconocidos:
        raise ValueError(f"Roles desconocidos: {', '.join(sorted(desconocidos))}")

    def dependencia(request: Request) -> Usuario:
        usuario: Usuario | None = getattr(request.state, "usuario", None)
        if usuario is None:  # ruta fuera de los prefijos protegidos
            chasis: Chasis = request.app.state.chasis
            usuario = chasis.usuario(request.headers.get("authorization"))
            request.state.usuario = usuario
        if roles and usuario.rol not in roles:
            raise AccesoDenegado(
                f"El rol {usuario.rol} no puede usar esta operación; requiere: {', '.join(roles)}"
            )
        return usuario

    return dependencia


def respuesta_problema(
    request: Request,
    status: int,
    detalle: str,
    *,
    titulo: str | None = None,
    cabeceras: Mapping[str, str] | None = None,
    **extensiones: Any,
) -> JSONResponse:
    """Respuesta de error RFC 9457 con el `trace_id` de la petición, para los servicios."""
    return JSONResponse(
        problema(
            status,
            detalle,
            getattr(request.state, "trace_id", None),
            titulo=titulo,
            instancia=request.url.path,
            **extensiones,
        ),
        status_code=status,
        media_type=TIPO_CONTENIDO_PROBLEMA,
        headers=dict(cabeceras or {}),
    )


def _registrar_rutas(app: FastAPI, chasis: Chasis) -> None:
    identidad = chasis.config.identidad

    @app.get("/health", response_model=Salud, tags=["salud"])
    def health() -> dict[str, str]:
        return cuerpo_salud(identidad)

    @app.get(
        "/ready",
        response_model=Salud,
        tags=["salud"],
        responses={503: {"model": Salud, "description": "Alguna dependencia no responde"}},
    )
    async def ready() -> JSONResponse:
        caidas = await dependencias_caidas(chasis.comprobaciones)
        if not chasis.disponibilidad.esta_lista():
            caidas.insert(0, "apagado en curso")
        if caidas:
            chasis.log.warning("no está listo: %s", ", ".join(caidas))
        return JSONResponse(cuerpo_salud(identidad, arriba=not caidas),
                            status_code=503 if caidas else 200)

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> PlainTextResponse:
        return PlainTextResponse(chasis.metricas.exponer(), media_type=TIPO_CONTENIDO_METRICAS)


def _registrar_manejadores(app: FastAPI) -> None:
    async def http(request: Request, exc: Exception) -> JSONResponse:
        assert isinstance(exc, HTTPException)
        detalle = _DETALLES.get(exc.status_code) or str(exc.detail)
        return respuesta_problema(request, exc.status_code, detalle, cabeceras=exc.headers)

    async def validacion(request: Request, exc: Exception) -> JSONResponse:
        assert isinstance(exc, RequestValidationError)
        errores = [
            {
                "campo": ".".join(str(p) for p in e["loc"]),
                "mensaje": str(e["msg"]).removeprefix("Value error, "),
            }
            for e in exc.errors()
        ]
        return respuesta_problema(
            request, 422, "Revise los campos enviados", titulo="Solicitud inválida",
            errors=errores,
        )

    async def no_autenticado(request: Request, exc: Exception) -> JSONResponse:
        return respuesta_problema(
            request, 401, str(exc), cabeceras={"WWW-Authenticate": "Bearer"}
        )

    async def acceso_denegado(request: Request, exc: Exception) -> JSONResponse:
        return respuesta_problema(request, 403, str(exc))

    app.add_exception_handler(HTTPException, http)
    app.add_exception_handler(RequestValidationError, validacion)
    app.add_exception_handler(NoAutenticado, no_autenticado)
    app.add_exception_handler(AccesoDenegado, acceso_denegado)


def _envolver_ciclo_de_vida(app: FastAPI, chasis: Chasis) -> None:
    original = app.router.lifespan_context

    @asynccontextmanager
    async def ciclo(aplicacion: Any) -> AsyncIterator[Any]:
        async with original(aplicacion) as estado:
            chasis.disponibilidad.marcar_lista()
            chasis.log.info("servicio listo en el nodo %s", chasis.config.identidad.nodo)
            try:
                yield estado
            finally:
                # Desde aquí /ready responde 503 y el balanceador deja de enviar tráfico.
                chasis.disponibilidad.marcar_no_lista()
                chasis.log.info("servicio detenido")

    app.router.lifespan_context = ciclo


class MiddlewareChasis:
    """Middleware ASGI: traza, JWT, métricas, log de acceso y 500 en Problem Details."""

    def __init__(self, app: ASGIApp, chasis: Chasis, rutas: list[BaseRoute]) -> None:
        self.app = app
        self.chasis = chasis
        self.rutas = rutas

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        inicio = time.perf_counter()
        cabeceras = Headers(scope=scope)
        traza = traza_de_peticion(cabeceras.get("traceparent"))
        estado = scope.setdefault("state", {})
        estado["trace_id"] = traza.trace_id
        token = usar_traza(traza)
        ruta = self._plantilla(scope)
        respuesta: dict[str, Any] = {"status": 500, "iniciada": False}

        async def enviar(mensaje: Message) -> None:
            if mensaje["type"] == "http.response.start":
                respuesta.update(status=mensaje["status"], iniciada=True)
                MutableHeaders(scope=mensaje)["traceparent"] = traza.traceparent()
            await send(mensaje)

        try:
            if self._protegida(scope["path"]):
                try:
                    estado["usuario"] = self.chasis.usuario(cabeceras.get("authorization"))
                except NoAutenticado as error:
                    await self._problema(scope, receive, enviar, 401, str(error), traza.trace_id,
                                         {"WWW-Authenticate": "Bearer"})
                    return
            await self.app(scope, receive, enviar)
        except Exception as error:
            # El texto de la excepción no se registra: puede traer datos de la petición.
            self.chasis.log.error("excepción no controlada en %s (%s)", ruta,
                                  type(error).__name__)
            if respuesta["iniciada"]:
                raise
            await self._problema(scope, receive, enviar, 500, "Error interno del servicio.",
                                 traza.trace_id)
        finally:
            segundos = time.perf_counter() - inicio
            status = int(respuesta["status"])
            self.chasis.metricas.registrar(ruta, status, segundos)
            nivel = logging.ERROR if status >= 500 else logging.WARNING if status >= 400 \
                else logging.INFO
            self.chasis.log.log(nivel, "%s %s %d %.1f ms", scope["method"], ruta, status,
                                segundos * 1000)
            restablecer_traza(token)

    def _protegida(self, ruta: str) -> bool:
        return any(ruta.startswith(prefijo) for prefijo in self.chasis.prefijos_protegidos)

    def _plantilla(self, scope: Scope) -> str:
        """Plantilla de la ruta (`/api/v1/eventos/{evento_id}`), nunca la URL real."""
        parcial = None
        for ruta in self.rutas:
            coincidencia, _ = ruta.matches(scope)
            if coincidencia == Match.FULL:
                return str(getattr(ruta, "path", RUTA_DESCONOCIDA))
            if coincidencia == Match.PARTIAL and parcial is None:  # p. ej. un 405
                parcial = str(getattr(ruta, "path", RUTA_DESCONOCIDA))
        return parcial or RUTA_DESCONOCIDA

    @staticmethod
    async def _problema(
        scope: Scope,
        receive: Receive,
        send: Send,
        status: int,
        detalle: str,
        trace_id: str,
        cabeceras: Mapping[str, str] | None = None,
    ) -> None:
        cuerpo = problema(status, detalle, trace_id, instancia=scope["path"])
        respuesta = JSONResponse(cuerpo, status_code=status, media_type=TIPO_CONTENIDO_PROBLEMA,
                                 headers=dict(cabeceras or {}))
        await respuesta(scope, receive, send)
