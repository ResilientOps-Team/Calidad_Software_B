"""Elige dónde se guardan los eventos según `ATED_REPOSITORIO` (memoria por defecto)."""

from __future__ import annotations

from domain.puertos import RepositorioEventos
from infrastructure.config import Config
from infrastructure.repositorio_cockroach import RepositorioEventosCockroach
from infrastructure.repositorio_memoria import RepositorioEventosEnMemoria


def crear_repositorio(config: Config) -> RepositorioEventos:
    if config.repositorio == "memoria":
        return RepositorioEventosEnMemoria()
    if config.repositorio == "cockroach":
        return RepositorioEventosCockroach(config.db_url)  # no se conecta hasta el primer uso
    raise ValueError(
        f"ATED_REPOSITORIO desconocido: {config.repositorio!r} (use 'memoria' o 'cockroach')"
    )
