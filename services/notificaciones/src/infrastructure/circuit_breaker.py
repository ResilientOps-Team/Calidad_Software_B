from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


class CircuitoAbierto(Exception):
    """El circuito está abierto: se falla rápido sin llamar al servicio."""


class CircuitBreaker:
    """Se abre tras `umbral` fallos seguidos (estándar del chasis: 5).

    Pasado el `enfriamiento` deja pasar una llamada de prueba (semiabierto): si funciona se
    cierra; si falla vuelve a abrirse.
    """

    def __init__(
        self,
        *,
        umbral: int = 5,
        enfriamiento: float = 30.0,
        reloj: Callable[[], float] = time.monotonic,
        excepciones: tuple[type[BaseException], ...] = (Exception,),
    ) -> None:
        self._umbral = umbral
        self._enfriamiento = enfriamiento
        self._reloj = reloj
        self._excepciones = excepciones
        self._fallos = 0
        self._abierto_desde: float | None = None

    @property
    def abierto(self) -> bool:
        return self._abierto_desde is not None

    def llamar(self, operacion: Callable[[], T]) -> T:
        if self._en_enfriamiento():
            raise CircuitoAbierto("circuito abierto")
        try:
            resultado = operacion()
        except self._excepciones:
            self._registrar_fallo()
            raise
        self._fallos = 0
        self._abierto_desde = None
        return resultado

    def _en_enfriamiento(self) -> bool:
        """Abierto y sin haber pasado el enfriamiento: no se deja pasar ninguna llamada."""
        return (
            self._abierto_desde is not None
            and self._reloj() - self._abierto_desde < self._enfriamiento
        )

    def _registrar_fallo(self) -> None:
        """Cuenta el fallo; abre el circuito en el umbral o si falla la prueba semiabierta."""
        self._fallos += 1
        if self._abierto_desde is not None or self._fallos >= self._umbral:
            self._abierto_desde = self._reloj()
