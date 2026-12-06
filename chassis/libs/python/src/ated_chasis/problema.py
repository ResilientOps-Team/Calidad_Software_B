"""Errores en JSON Problem Details (RFC 9457) con la extensión `trace_id` del chasis."""

from __future__ import annotations

from http import HTTPStatus
from typing import Any

TIPO_CONTENIDO_PROBLEMA = "application/problem+json"


def titulo_de(status: int) -> str:
    """Frase estándar del código HTTP; RFC 9457 §4.2.1 la pide para `type: about:blank`."""
    try:
        return HTTPStatus(status).phrase
    except ValueError:
        return "Error"


def problema(
    status: int,
    detalle: str,
    trace_id: str | None,
    *,
    titulo: str | None = None,
    tipo: str = "about:blank",
    instancia: str | None = None,
    errores: list[dict[str, str]] | None = None,
    **extensiones: Any,
) -> dict[str, Any]:
    """Cuerpo del error. Siempre trae `type`, `title`, `status`, `detail` y `trace_id`."""
    if not 400 <= status <= 599:
        raise ValueError(f"Un problema necesita un código 4xx o 5xx, no {status}")
    cuerpo: dict[str, Any] = {
        "type": tipo,
        "title": titulo or titulo_de(status),
        "status": status,
        "detail": detalle,
    }
    if instancia is not None:
        cuerpo["instance"] = instancia
    cuerpo["trace_id"] = trace_id
    if errores:
        cuerpo["errors"] = errores
    cuerpo.update(extensiones)
    return cuerpo
