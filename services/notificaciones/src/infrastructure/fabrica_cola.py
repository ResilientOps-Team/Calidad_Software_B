"""Elige la implementación de la cola según `ATED_COLA` (memoria por defecto)."""

from __future__ import annotations

from domain.puertos import ColaMensajes
from infrastructure.cola_memoria import ColaEnMemoria
from infrastructure.cola_rabbitmq import ColaRabbitMQ
from infrastructure.config import Config


def crear_cola(config: Config) -> ColaMensajes:
    if config.cola == "memoria":
        return ColaEnMemoria()
    if config.cola == "rabbitmq":
        return ColaRabbitMQ(config.rabbitmq_url)  # no se conecta hasta el primer uso
    raise ValueError(f"ATED_COLA desconocida: {config.cola!r} (use 'memoria' o 'rabbitmq')")
