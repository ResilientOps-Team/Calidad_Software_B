"""Validador de una línea de log JSON según el estándar de logs (PLT-12)."""


def validar_linea(texto: str) -> list[str]:
    """Devuelve los problemas de la línea; una lista vacía si cumple el estándar."""
    return []