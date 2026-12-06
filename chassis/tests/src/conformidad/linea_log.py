"""Validador de una línea de log JSON según el estándar de logs (PLT-12)."""

import json
import re
from datetime import datetime, timedelta

CAMPOS = ("timestamp", "level", "service", "version", "node", "trace_id", "message")
NIVELES = ("DEBUG", "INFO", "WARN", "ERROR")
TRACE_ID = re.compile(r"[0-9a-f]{32}")


def validar_linea(texto: str) -> list[str]:
    """Devuelve los problemas de la línea; una lista vacía si cumple el estándar."""
    try:
        evento = json.loads(texto)
    except json.JSONDecodeError:
        return ["no es un objeto JSON"]
    if not isinstance(evento, dict):
        return ["no es un objeto JSON"]
    faltan = [campo for campo in CAMPOS if campo not in evento]
    if faltan:
        return ["faltan " + ", ".join(faltan)]
    problemas = []
    if evento["level"] not in NIVELES:
        problemas.append(f"level '{evento['level']}' no es {'/'.join(NIVELES)}")
    try:
        instante = datetime.fromisoformat(str(evento["timestamp"]))
    except ValueError:
        problemas.append("timestamp no es ISO-8601")
    else:
        if instante.utcoffset() != timedelta(0):
            problemas.append("timestamp no está en UTC")
    if not TRACE_ID.fullmatch(str(evento["trace_id"])):
        problemas.append("trace_id no tiene 32 caracteres hexadecimales")
    return problemas