"""Validador de una línea de log JSON según el estándar de logs (PLT-12)."""

import json
import re
from datetime import datetime, timedelta

CAMPOS = ("timestamp", "level", "service", "version", "node", "trace_id", "message")
NIVELES = ("DEBUG", "INFO", "WARN", "ERROR")
TRACE_ID = re.compile(r"[0-9a-f]{32}")


def _objeto_json(texto: str) -> dict | None:
    try:
        valor = json.loads(texto)
    except json.JSONDecodeError:
        return None
    return valor if isinstance(valor, dict) else None


def _problema_de_level(level: object) -> str | None:
    if level not in NIVELES:
        return f"level '{level}' no es {'/'.join(NIVELES)}"
    return None


def _problema_de_timestamp(timestamp: object) -> str | None:
    try:
        instante = datetime.fromisoformat(str(timestamp))
    except ValueError:
        return "timestamp no es ISO-8601"
    if instante.utcoffset() != timedelta(0):
        return "timestamp no está en UTC"
    return None


def _problema_de_trace_id(trace_id: object) -> str | None:
    if not TRACE_ID.fullmatch(str(trace_id)):
        return "trace_id no tiene 32 caracteres hexadecimales"
    return None


def validar_linea(texto: str) -> list[str]:
    """Devuelve los problemas de la línea; una lista vacía si cumple el estándar."""
    evento = _objeto_json(texto)
    if evento is None:
        return ["no es un objeto JSON"]
    faltan = [campo for campo in CAMPOS if campo not in evento]
    if faltan:
        return ["faltan " + ", ".join(faltan)]
    problemas = (
        _problema_de_level(evento["level"]),
        _problema_de_timestamp(evento["timestamp"]),
        _problema_de_trace_id(evento["trace_id"]),
    )
    return [problema for problema in problemas if problema]