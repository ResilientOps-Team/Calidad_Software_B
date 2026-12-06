"""Validador de una línea de log JSON según el estándar de logs (PLT-12)."""

import json

CAMPOS = ("timestamp", "level", "service", "version", "node", "trace_id", "message")
NIVELES = ("DEBUG", "INFO", "WARN", "ERROR")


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
    return problemas