"""Configuración solo desde variables `ATED_*` (estándar de configuración del chasis)."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

NODO_POR_DEFECTO = "local"
EMISOR_JWT_POR_DEFECTO = "ated-dev"  # el del emisor de tokens del gateway (PLT-15)


class ErrorDeConfig(ValueError):
    """La configuración no permite arrancar el servicio."""


@dataclass(frozen=True)
class IdentidadServicio:
    """Lo que el servicio dice de sí mismo en /health, en los logs y en las métricas."""

    servicio: str
    version: str
    nodo: str


@dataclass(frozen=True)
class Config:
    identidad: IdentidadServicio
    puerto: int
    jwt_secreto: str | None
    jwt_emisor: str


def leer_config(
    servicio: str, version: str, puerto: int, entorno: Mapping[str, str] | None = None
) -> Config:
    """Lee la configuración común. Los argumentos son los valores por defecto del servicio.

    | Variable | Si falta o está vacía |
    |----------|-----------------------|
    | `ATED_SERVICE_NAME` | `servicio` |
    | `ATED_SERVICE_VERSION` | `version` |
    | `ATED_NODO` | `local` |
    | `ATED_PORT` | `puerto` (entero de 1 a 65535; si no, `ErrorDeConfig`) |
    | `ATED_JWT_SECRET` | `None`: el adaptador no arranca si hay rutas protegidas |
    | `ATED_JWT_ISSUER` | `ated-dev` |
    """
    variables = os.environ if entorno is None else entorno

    def valor(nombre: str, por_defecto: str) -> str:
        return variables.get(nombre, "").strip() or por_defecto

    texto_puerto = variables.get("ATED_PORT", "").strip()
    if texto_puerto:
        if not texto_puerto.isdigit() or not 1 <= int(texto_puerto) <= 65535:
            raise ErrorDeConfig(f"ATED_PORT debe ser un entero de 1 a 65535: {texto_puerto!r}")
        puerto = int(texto_puerto)

    return Config(
        identidad=IdentidadServicio(
            servicio=valor("ATED_SERVICE_NAME", servicio),
            version=valor("ATED_SERVICE_VERSION", version),
            nodo=valor("ATED_NODO", NODO_POR_DEFECTO),
        ),
        puerto=puerto,
        # El secreto no se recorta: un espacio podría ser parte de él.
        jwt_secreto=variables.get("ATED_JWT_SECRET") or None,
        jwt_emisor=valor("ATED_JWT_ISSUER", EMISOR_JWT_POR_DEFECTO),
    )
