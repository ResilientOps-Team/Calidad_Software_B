"""`/health` y `/ready` (estándar de salud del chasis), sin depender de un framework HTTP."""

from __future__ import annotations

import asyncio
import inspect
import threading
from collections.abc import Awaitable, Callable, Mapping
from typing import Any

from ated_chasis.config import IdentidadServicio

# Una comprobación de /ready: devuelve True si la dependencia responde. Puede ser async.
Comprobacion = Callable[[], bool | Awaitable[bool]]
TIMEOUT_COMPROBACION = 2.0  # segundos, el timeout de las llamadas entre servicios


def cuerpo_salud(identidad: IdentidadServicio, arriba: bool = True) -> dict[str, str]:
    return {
        "status": "UP" if arriba else "DOWN",
        "service": identidad.servicio,
        "version": identidad.version,
        "node": identidad.nodo,
    }


class Disponibilidad:
    """Si el servicio acepta tráfico. Al recibir SIGTERM pasa a "no lista" y /ready da 503."""

    def __init__(self) -> None:
        self._lista = True
        self._candado = threading.Lock()

    def marcar_lista(self) -> None:
        with self._candado:
            self._lista = True

    def marcar_no_lista(self) -> None:
        with self._candado:
            self._lista = False

    def esta_lista(self) -> bool:
        with self._candado:
            return self._lista


async def dependencias_caidas(comprobaciones: Mapping[str, Comprobacion]) -> list[str]:
    """Nombres de las comprobaciones que fallan, lanzan una excepción o tardan más de 2 s."""

    async def responde(comprobar: Comprobacion) -> bool:
        try:
            resultado: Any = comprobar()
            if inspect.isawaitable(resultado):
                resultado = await asyncio.wait_for(resultado, TIMEOUT_COMPROBACION)
            return bool(resultado)
        except Exception:
            return False

    resultados = await asyncio.gather(*(responde(c) for c in comprobaciones.values()))
    return [nombre for nombre, ok in zip(comprobaciones, resultados, strict=True) if not ok]
