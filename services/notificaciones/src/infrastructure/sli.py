"""SLIs propios de notificaciones en formato Prometheus (EVT-18).

- `notificaciones_entrega_segundos`: histograma del tiempo desde que el mensaje se encola hasta
  que se envía (o falla), por `resultado`. Alimenta el SLO 4: 99 % de los mensajes en < 60 s
  (bucket `le="60.0"` sobre el total).
- `notificaciones_cola_profundidad` y `notificaciones_cola_dlq_profundidad`: mensajes esperando
  en la cola y en la dead-letter queue.

El worker llama a `registrar` por cada mensaje que procesa.
"""

from __future__ import annotations

import threading
from collections.abc import Mapping

# Termina en 60 s (SLO 4) y sigue hasta 10 min para ver campañas lentas.
ENTREGA_LIMITES = (0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0, 600.0)
RESULTADOS = ("enviado", "fallido")


class SliEntrega:
    def __init__(self, servicio: str, limites: tuple[float, ...] = ENTREGA_LIMITES) -> None:
        self._servicio = servicio
        self._limites = limites
        self._buckets = {r: [0] * len(limites) for r in RESULTADOS}
        self._cuenta = dict.fromkeys(RESULTADOS, 0)
        self._suma = dict.fromkeys(RESULTADOS, 0.0)
        self._candado = threading.Lock()

    def registrar(self, segundos: float, *, enviado: bool) -> None:
        segundos = max(0.0, segundos)
        resultado = "enviado" if enviado else "fallido"
        with self._candado:
            self._cuenta[resultado] += 1
            self._suma[resultado] += segundos
            for i, limite in enumerate(self._limites):
                if segundos <= limite:
                    self._buckets[resultado][i] += 1

    def exponer(
        self, profundidad: Mapping[str, int], profundidad_dlq: Mapping[str, int]
    ) -> str:
        lineas = self._histograma()
        lineas += self._gauge(
            "notificaciones_cola_profundidad", "Mensajes esperando en la cola.", profundidad
        )
        lineas += self._gauge(
            "notificaciones_cola_dlq_profundidad",
            "Mensajes en la dead-letter queue.",
            profundidad_dlq,
        )
        return "\n".join(lineas) + "\n"

    def _histograma(self) -> list[str]:
        nombre = "notificaciones_entrega_segundos"
        lineas = [
            f"# HELP {nombre} Segundos desde que se encola un mensaje hasta que se envía.",
            f"# TYPE {nombre} histogram",
        ]
        with self._candado:
            for resultado in RESULTADOS:
                et = f'service="{self._servicio}",resultado="{resultado}"'
                buckets = zip(self._limites, self._buckets[resultado], strict=True)
                for limite, acumulado in buckets:
                    lineas.append(f'{nombre}_bucket{{{et},le="{limite!r}"}} {acumulado}')
                cuenta = self._cuenta[resultado]
                lineas.append(f'{nombre}_bucket{{{et},le="+Inf"}} {cuenta}')
                lineas.append(f"{nombre}_sum{{{et}}} {self._suma[resultado]!r}")
                lineas.append(f"{nombre}_count{{{et}}} {cuenta}")
        return lineas

    def _gauge(self, nombre: str, ayuda: str, valores: Mapping[str, int]) -> list[str]:
        lineas = [f"# HELP {nombre} {ayuda}", f"# TYPE {nombre} gauge"]
        for cola, valor in sorted(valores.items()):
            lineas.append(f'{nombre}{{service="{self._servicio}",cola="{cola}"}} {valor}')
        return lineas
