"""Elige dónde se guardan las campañas según `ATED_REPOSITORIO` (memoria por defecto)."""

from __future__ import annotations

from domain.puertos import RepositorioCampanas
from infrastructure.config import Config
from infrastructure.repositorio_cockroach import RepositorioCampanasCockroach
from infrastructure.repositorio_memoria import RepositorioCampanasEnMemoria


def crear_repositorio(config: Config) -> RepositorioCampanas:
    if config.repositorio == "memoria":
        return RepositorioCampanasEnMemoria()
    if config.repositorio == "cockroach":
        return RepositorioCampanasCockroach(config.db_url)  # no se conecta hasta el primer uso
    raise ValueError(
        f"ATED_REPOSITORIO desconocido: {config.repositorio!r} (use 'memoria' o 'cockroach')"
    )
