"""Trazabilidad con W3C Trace Context Level 1 (https://www.w3.org/TR/trace-context/).

Una cabecera `traceparent` inválida se ignora y se inicia una traza nueva: nunca se rechaza la
petición (secciones 3.2.2.3 y 4.3 de la especificación).
"""

from __future__ import annotations

import secrets
from contextvars import ContextVar, Token
from dataclasses import dataclass

_HEX = frozenset("0123456789abcdef")
_LARGO_V00 = 55


@dataclass(frozen=True)
class Traza:
    trace_id: str  # 32 hexadecimales: el `trace_id` de los logs y los errores
    span_id: str  # 16 hexadecimales: el tramo de este servicio
    muestreada: bool = True

    def traceparent(self) -> str:
        """Cabecera para la respuesta y para las llamadas salientes (este tramo es el padre)."""
        return f"00-{self.trace_id}-{self.span_id}-{'01' if self.muestreada else '00'}"


def _es_hex(texto: str, largo: int) -> bool:
    return len(texto) == largo and set(texto) <= _HEX


def leer_traceparent(cabecera: str | None) -> tuple[str, bool] | None:
    """`(trace_id, muestreada)` si la cabecera es válida; `None` si falta o es inválida."""
    if not cabecera:
        return None
    valor = cabecera.strip(" \t")
    if len(valor) < _LARGO_V00:
        return None
    version = valor[:2]
    if not _es_hex(version, 2) or version == "ff":
        return None
    # La versión 00 mide exactamente 55; una superior puede traer campos extra tras un "-".
    if version == "00" and len(valor) != _LARGO_V00:
        return None
    if len(valor) > _LARGO_V00 and valor[_LARGO_V00] != "-":
        return None
    if (valor[2], valor[35], valor[52]) != ("-", "-", "-"):
        return None
    trace_id, parent_id, flags = valor[3:35], valor[36:52], valor[53:55]
    if not (_es_hex(trace_id, 32) and _es_hex(parent_id, 16) and _es_hex(flags, 2)):
        return None
    if trace_id == "0" * 32 or parent_id == "0" * 16:
        return None
    return trace_id, bool(int(flags, 16) & 0x01)


def nuevo_id(bytes_: int) -> str:
    """Identificador aleatorio en hexadecimal minúscula, nunca todo ceros."""
    while True:
        identificador = secrets.token_hex(bytes_)
        if identificador.strip("0"):
            return identificador


def traza_de_peticion(cabecera: str | None) -> Traza:
    """Continúa la traza que llega en `traceparent` o empieza una nueva."""
    leida = leer_traceparent(cabecera)
    if leida is None:
        return Traza(trace_id=nuevo_id(16), span_id=nuevo_id(8))
    trace_id, muestreada = leida
    return Traza(trace_id=trace_id, span_id=nuevo_id(8), muestreada=muestreada)


_traza_actual: ContextVar[Traza | None] = ContextVar("ated_chasis_traza", default=None)


def traza_actual() -> Traza | None:
    """La traza de la petición en curso (la fija el adaptador HTTP)."""
    return _traza_actual.get()


def usar_traza(traza: Traza) -> Token[Traza | None]:
    return _traza_actual.set(traza)


def restablecer_traza(token: Token[Traza | None]) -> None:
    _traza_actual.reset(token)


def cabeceras_salientes() -> dict[str, str]:
    """Cabeceras para propagar la traza a otro servicio o a un mensaje del broker.

    Fuera de una petición (p. ej. en un worker) empieza una traza nueva.
    """
    traza = traza_actual() or traza_de_peticion(None)
    return {"traceparent": traza.traceparent()}
