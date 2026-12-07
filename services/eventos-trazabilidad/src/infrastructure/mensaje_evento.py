"""Mensaje `evento.registrado` (EVT-10): cuerpo y cabecera `traceparent`.

El cuerpo es el mismo recurso que devuelve `GET /api/v1/eventos/{id}` (esquema `EventoRespuesta`
de `api/openapi.yaml`; `tests/contrato` lo comprueba), así un consumidor no necesita otro contrato.
"""

from __future__ import annotations

import secrets
from dataclasses import asdict
from datetime import datetime
from enum import Enum
from typing import Any

from domain.evento import Evento

TIPO_MENSAJE = "evento.registrado"


def nuevo_traceparent(trace_id: str) -> str:
    """W3C Trace Context: misma traza, tramo nuevo (la publicación) y muestreada."""
    return f"00-{trace_id}-{_nuevo_tramo()}-01"


def _nuevo_tramo() -> str:
    while (tramo := secrets.token_hex(8)) == "0" * 16:  # W3C: el parent-id no puede ser ceros
        continue  # pragma: no cover  (probabilidad 2^-64)
    return tramo


def cuerpo_evento_registrado(evento: Evento) -> dict[str, Any]:
    return {
        "id": str(evento.id),
        "trace_id": evento.trace_id,
        "nodo": evento.nodo,
        "registrado_en": evento.registrado_en.isoformat(),
        "entrada": _a_json(asdict(evento.entrada)),
        "derivados": _a_json(asdict(evento.derivados)),
    }


def _a_json(datos: dict[str, Any]) -> dict[str, Any]:
    return {campo: _valor(valor) for campo, valor in datos.items()}


def _valor(valor: Any) -> Any:
    if isinstance(valor, Enum):
        return valor.value
    if isinstance(valor, datetime):
        return valor.isoformat()
    return valor
