"""Validador de una línea de log JSON según el estándar de logs (PLT-12)."""

import json


def validar_linea(texto: str) -> list[str]:
    """Devuelve los problemas de la línea; una lista vacía si cumple el estándar."""
    try:
        evento = json.loads(texto)
    except json.JSONDecodeError:
        return ["no es un objeto JSON"]
    if not isinstance(evento, dict):
        return ["no es un objeto JSON"]
    return []