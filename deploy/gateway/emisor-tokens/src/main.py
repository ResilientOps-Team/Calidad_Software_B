"""Emisor y validador de tokens de desarrollo del gateway (PLT-15).

- POST /auth/token  -> emite un JWT para un usuario y rol (público, solo desarrollo).
- GET  /verificar   -> lo llama Traefik (forwardAuth) antes de cada API no pública:
                       200 si el token es válido, 401 en formato RFC 9457 si no.
- GET  /health, /ready, /metrics -> estándares del chasis.
"""

from __future__ import annotations

import json
import os
import re
import secrets
import sys
import time
from collections import defaultdict

from tokens import ROLES, TokenInvalido, emitir, verificar

SERVICIO = os.environ.get("ATED_SERVICE_NAME", "emisor-tokens")
VERSION = os.environ.get("ATED_SERVICE_VERSION", "0.1.0")
NODO = os.environ.get("ATED_NODO", "centro")
SECRETO = os.environ.get("ATED_JWT_SECRET", "solo-desarrollo-cambiar")
TTL = int(os.environ.get("ATED_JWT_TTL", "3600"))

_TRACEPARENT = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}$")
_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0)

_peticiones: dict[tuple[str, str], int] = defaultdict(int)
_duracion_buckets: dict[tuple[str, str, float], int] = defaultdict(int)
_duracion_suma: dict[tuple[str, str], float] = defaultdict(float)
_duracion_cuenta: dict[tuple[str, str], int] = defaultdict(int)


def _trace_id(cabeceras: dict[str, str]) -> str:
    coincidencia = _TRACEPARENT.match(cabeceras.get("traceparent", ""))
    return coincidencia.group(1) if coincidencia else secrets.token_hex(16)


def _log(nivel: str, mensaje: str, trace_id: str, **extra: object) -> None:
    linea = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "Z",
        "level": nivel,
        "service": SERVICIO,
        "version": VERSION,
        "node": NODO,
        "trace_id": trace_id,
        "message": mensaje,
        **extra,
    }
    print(json.dumps(linea, ensure_ascii=False), file=sys.stdout, flush=True)


def _problema(status: int, titulo: str, detalle: str, instancia: str, trace_id: str) -> dict:
    return {
        "type": "about:blank",
        "title": titulo,
        "status": status,
        "detail": detalle,
        "instance": instancia,
        "trace_id": trace_id,
    }


def _metricas() -> str:
    lineas = [
        "# HELP http_requests_total Peticiones HTTP atendidas",
        "# TYPE http_requests_total counter",
    ]
    for (ruta, status), valor in sorted(_peticiones.items()):
        lineas.append(f'http_requests_total{{service="{SERVICIO}",route="{ruta}",status="{status}"}} {valor}')
    lineas += [
        "# HELP http_request_duration_seconds Duración de cada petición",
        "# TYPE http_request_duration_seconds histogram",
    ]
    for (ruta, status), cuenta in sorted(_duracion_cuenta.items()):
        etiquetas = f'service="{SERVICIO}",route="{ruta}",status="{status}"'
        for limite in _BUCKETS:
            lineas.append(
                f'http_request_duration_seconds_bucket{{{etiquetas},le="{limite}"}} '
                f"{_duracion_buckets[(ruta, status, limite)]}"
            )
        lineas.append(f'http_request_duration_seconds_bucket{{{etiquetas},le="+Inf"}} {cuenta}')
        lineas.append(f"http_request_duration_seconds_sum{{{etiquetas}}} {_duracion_suma[(ruta, status)]}")
        lineas.append(f"http_request_duration_seconds_count{{{etiquetas}}} {cuenta}")
    return "\n".join(lineas) + "\n"


def _registrar(ruta: str, status: int, segundos: float) -> None:
    clave = (ruta, str(status))
    _peticiones[clave] += 1
    _duracion_cuenta[clave] += 1
    _duracion_suma[clave] += segundos
    for limite in _BUCKETS:
        if segundos <= limite:
            _duracion_buckets[(ruta, str(status), limite)] += 1


async def _leer_cuerpo(receive) -> bytes:
    cuerpo = b""
    while True:
        mensaje = await receive()
        cuerpo += mensaje.get("body", b"")
        if not mensaje.get("more_body"):
            return cuerpo


def _atender(metodo: str, ruta: str, cabeceras: dict[str, str], cuerpo: bytes, trace_id: str):
    """Devuelve (ruta_plantilla, status, tipo, cuerpo, cabeceras_extra)."""
    if ruta == "/health" and metodo == "GET":
        salud = {"status": "UP", "service": SERVICIO, "version": VERSION, "node": NODO}
        return ruta, 200, "application/json", salud, {}
    if ruta == "/ready" and metodo == "GET":
        return ruta, 200, "application/json", {"status": "READY", "checks": {}}, {}
    if ruta == "/metrics" and metodo == "GET":
        return ruta, 200, "text/plain; version=0.0.4", _metricas(), {}

    if ruta == "/auth/token" and metodo == "POST":
        try:
            datos = json.loads(cuerpo or b"{}")
            if not isinstance(datos, dict):
                raise TypeError("El cuerpo debe ser un objeto JSON")
        except (ValueError, TypeError):
            detalle = 'Cuerpo esperado: {"usuario": "...", "rol": "operador|funcionario|autoridad"}'
            return (
                ruta,
                400,
                "application/problem+json",
                _problema(400, "Solicitud inválida", detalle, ruta, trace_id),
                {},
            )
        try:
            token = emitir(str(datos.get("usuario", "")), str(datos.get("rol", "")), SECRETO, TTL)
        except ValueError as error:
            return (
                ruta,
                400,
                "application/problem+json",
                _problema(400, "Solicitud inválida", str(error), ruta, trace_id),
                {},
            )
        respuesta = {"access_token": token, "token_type": "Bearer", "expires_in": TTL, "roles": list(ROLES)}
        return ruta, 200, "application/json", respuesta, {}

    if ruta == "/verificar":
        autorizacion = cabeceras.get("authorization", "")
        if not autorizacion.lower().startswith("bearer "):
            return (
                ruta,
                401,
                "application/problem+json",
                _problema(
                    401,
                    "No autenticado",
                    "Falta la cabecera Authorization: Bearer <token>",
                    cabeceras.get("x-forwarded-uri", ruta),
                    trace_id,
                ),
                {"www-authenticate": 'Bearer realm="ated"'},
            )
        try:
            identidad = verificar(autorizacion[7:].strip(), SECRETO)
        except TokenInvalido as error:
            return (
                ruta,
                401,
                "application/problem+json",
                _problema(
                    401,
                    "No autenticado",
                    str(error),
                    cabeceras.get("x-forwarded-uri", ruta),
                    trace_id,
                ),
                {"www-authenticate": 'Bearer realm="ated", error="invalid_token"'},
            )
        extra = {"x-ated-usuario": identidad.usuario, "x-ated-rol": identidad.rol}
        return ruta, 200, "application/json", {"usuario": identidad.usuario, "rol": identidad.rol}, extra

    return (
        "otra",
        404,
        "application/problem+json",
        _problema(404, "No encontrado", f"{metodo} {ruta} no existe", ruta, trace_id),
        {},
    )


async def app(scope, receive, send):
    if scope["type"] == "lifespan":
        while True:
            mensaje = await receive()
            if mensaje["type"] == "lifespan.startup":
                await send({"type": "lifespan.startup.complete"})
            elif mensaje["type"] == "lifespan.shutdown":
                await send({"type": "lifespan.shutdown.complete"})
                return
    if scope["type"] != "http":
        return

    inicio = time.perf_counter()
    cabeceras = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}
    trace_id = _trace_id(cabeceras)
    cuerpo = await _leer_cuerpo(receive)
    plantilla, status, tipo, contenido, extra = _atender(scope["method"], scope["path"], cabeceras, cuerpo, trace_id)

    datos = contenido.encode() if isinstance(contenido, str) else json.dumps(contenido, ensure_ascii=False).encode()
    salida = [(b"content-type", tipo.encode())] + [(k.encode(), v.encode()) for k, v in extra.items()]
    await send({"type": "http.response.start", "status": status, "headers": salida})
    await send({"type": "http.response.body", "body": datos})

    segundos = time.perf_counter() - inicio
    _registrar(plantilla, status, segundos)
    if plantilla not in ("/health", "/ready", "/metrics"):
        _log(
            "INFO" if status < 500 else "ERROR",
            f"{scope['method']} {plantilla} {status}",
            trace_id,
            duration_ms=round(segundos * 1000, 2),
        )
