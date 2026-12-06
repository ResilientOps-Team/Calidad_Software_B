from __future__ import annotations

import re

# Datos de cada destinatario que se pueden insertar en el asunto y el cuerpo del mensaje.
MARCADORES: tuple[str, ...] = ("nombres", "cultivo", "region")

_MARCADOR = re.compile(r"\{([^{}]*)\}")


def marcadores_desconocidos(texto: str) -> list[str]:
    """Marcadores `{...}` del texto que no están en MARCADORES, en orden y sin repetir."""
    vistos: list[str] = []
    for nombre in _MARCADOR.findall(texto):
        if nombre not in MARCADORES and nombre not in vistos:
            vistos.append(nombre)
    return vistos
