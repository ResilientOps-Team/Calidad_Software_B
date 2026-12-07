"""Métricas HTTP en el formato de texto 0.0.4 de Prometheus (estándar de métricas del chasis).

`http_requests_total` y el histograma `http_request_duration_seconds`, con las etiquetas
`service`, `route` (la plantilla de la ruta, nunca la URL real) y `status`. De ellas salen los SLIs
de latencia y de errores del servicio (EVT-18).

# TODO(EVT-05): mover a chassis/libs/python; es la misma lógica que `ated_chasis.metricas`.
"""

from __future__ import annotations

import math
import threading
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from fastapi import Request, Response

TIPO_CONTENIDO_METRICAS = "text/plain; version=0.0.4; charset=utf-8"
RUTA_DESCONOCIDA = "desconocida"  # lo que no coincide con ninguna ruta (404)

# Los límites por defecto de Prometheus más 0.3 y 2: miden el SLO de 300 ms y el timeout de 2 s.
LIMITES = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.3, 0.5, 1.0, 2.0, 2.5, 5.0, 10.0)


@dataclass
class _Serie:
    buckets: list[int]  # acumulados: buckets[i] cuenta las duraciones <= LIMITES[i]
    cuenta: int = 0
    suma: float = 0.0


@dataclass
class Metricas:
    servicio: str
    limites: tuple[float, ...] = LIMITES
    _series: dict[tuple[str, int], _Serie] = field(default_factory=dict, init=False)
    _candado: threading.Lock = field(default_factory=threading.Lock, init=False)

    def __post_init__(self) -> None:
        if not self.limites or list(self.limites) != sorted(set(self.limites)):
            raise ValueError("Los límites del histograma deben ser crecientes y sin repetir")

    def registrar(self, ruta: str, status: int, segundos: float) -> None:
        segundos = max(0.0, segundos)
        with self._candado:
            serie = self._series.setdefault((ruta, status), _Serie([0] * len(self.limites)))
            serie.cuenta += 1
            serie.suma += segundos
            for i, limite in enumerate(self.limites):
                if segundos <= limite:
                    serie.buckets[i] += 1

    def exponer(self) -> str:
        with self._candado:
            series = sorted(
                (clave, _Serie(list(s.buckets), s.cuenta, s.suma))
                for clave, s in self._series.items()
            )
        lineas = [
            "# HELP http_requests_total Peticiones HTTP atendidas.",
            "# TYPE http_requests_total counter",
        ]
        for (ruta, status), serie in series:
            lineas.append(f"http_requests_total{{{self._etiquetas(ruta, status)}}} {serie.cuenta}")
        lineas += [
            "# HELP http_request_duration_seconds Duración de las peticiones HTTP en segundos.",
            "# TYPE http_request_duration_seconds histogram",
        ]
        for (ruta, status), serie in series:
            etiquetas = self._etiquetas(ruta, status)
            for limite, acumulado in zip(self.limites, serie.buckets, strict=True):
                lineas.append(
                    f'http_request_duration_seconds_bucket{{{etiquetas},le="{_numero(limite)}"}}'
                    f" {acumulado}"
                )
            lineas.append(
                f'http_request_duration_seconds_bucket{{{etiquetas},le="+Inf"}} {serie.cuenta}'
            )
            lineas.append(f"http_request_duration_seconds_sum{{{etiquetas}}} {serie.suma!r}")
            lineas.append(f"http_request_duration_seconds_count{{{etiquetas}}} {serie.cuenta}")
        return "\n".join(lineas) + "\n"

    def _etiquetas(self, ruta: str, status: int) -> str:
        return f'service="{_escapar(self.servicio)}",route="{_escapar(ruta)}",status="{status}"'


def _numero(valor: float) -> str:
    return repr(valor) if math.isfinite(valor) else "+Inf"


def _escapar(valor: str) -> str:
    return valor.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\n")


async def middleware_metricas(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    metricas: Metricas = request.app.state.metricas
    inicio = time.perf_counter()
    status = 500
    try:
        respuesta = await call_next(request)
        status = respuesta.status_code
        return respuesta
    finally:
        ruta = getattr(request.scope.get("route"), "path", None) or RUTA_DESCONOCIDA
        metricas.registrar(ruta, status, time.perf_counter() - inicio)
