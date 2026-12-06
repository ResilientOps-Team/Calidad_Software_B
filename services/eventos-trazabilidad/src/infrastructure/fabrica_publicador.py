"""Elige adónde se publica `evento.registrado` según `ATED_PUBLICADOR` (memoria por defecto)."""

from __future__ import annotations

from domain.puertos import PublicadorEventos
from infrastructure.config import Config
from infrastructure.publicador_memoria import PublicadorEventosEnMemoria
from infrastructure.publicador_rabbitmq import PublicadorEventosRabbitMQ


def crear_publicador(config: Config) -> PublicadorEventos:
    if config.publicador == "memoria":
        return PublicadorEventosEnMemoria()
    if config.publicador == "rabbitmq":
        # No se conecta hasta el primer uso.
        return PublicadorEventosRabbitMQ(config.rabbitmq_url, servicio=config.service_name)
    raise ValueError(
        f"ATED_PUBLICADOR desconocido: {config.publicador!r} (use 'memoria' o 'rabbitmq')"
    )
