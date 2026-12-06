from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    """Configuración solo desde variables `ATED_*` (estándar de configuración del chasis).

    Los valores por defecto sirven para desarrollo local y no llevan credenciales: el usuario y
    la contraseña del broker llegan en `ATED_RABBITMQ_URL` (deploy/docker-compose.yml).
    """

    service_name: str = "notificaciones"
    version: str = "0.1.0"
    nodo: str = "centro"
    rabbitmq_url: str = "amqp://localhost:5672/"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    padron_url: str = "http://localhost:8081"

    @classmethod
    def desde_entorno(cls) -> Config:
        base = cls()
        return cls(
            service_name=os.getenv("ATED_SERVICE_NAME", base.service_name),
            version=os.getenv("ATED_SERVICE_VERSION", base.version),
            nodo=os.getenv("ATED_NODO", base.nodo),
            rabbitmq_url=os.getenv("ATED_RABBITMQ_URL", base.rabbitmq_url),
            smtp_host=os.getenv("ATED_SMTP_HOST", base.smtp_host),
            smtp_port=int(os.getenv("ATED_SMTP_PORT", str(base.smtp_port))),
            padron_url=os.getenv("ATED_PADRON_URL", base.padron_url),
        )
