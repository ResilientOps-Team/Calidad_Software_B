from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    service_name: str
    version: str
    nodo: str
    rabbitmq_url: str
    smtp_host: str
    smtp_port: int
    padron_url: str
    cola: str = "memoria"  # 'memoria' o 'rabbitmq'
    repositorio: str = "memoria"  # 'memoria' o 'cockroach'
    db_url: str = ""
    smtp_latencia_ms: int = 0  # latencia simulada del envío (experimento de escalabilidad)

    @classmethod
    def desde_entorno(cls) -> Config:
        return cls(
            service_name=os.getenv("ATED_SERVICE_NAME", "notificaciones"),
            version=os.getenv("ATED_SERVICE_VERSION", "0.1.0"),
            nodo=os.getenv("ATED_NODO", "centro"),
            rabbitmq_url=os.getenv("ATED_RABBITMQ_URL", "amqp://guest:guest@rabbitmq:5672/"),
            smtp_host=os.getenv("ATED_SMTP_HOST", "mailpit"),
            smtp_port=int(os.getenv("ATED_SMTP_PORT", "1025")),
            padron_url=os.getenv("ATED_PADRON_URL", "http://padron-ciudadano:8081"),
            cola=os.getenv("ATED_COLA", "memoria"),
            repositorio=os.getenv("ATED_REPOSITORIO", "memoria"),
            db_url=_url_base_de_datos(),
            smtp_latencia_ms=int(os.getenv("ATED_SMTP_LATENCIA_MS", "0")),
        )


def _url_base_de_datos() -> str:
    """`ATED_DATABASE_URL` si existe; si no, se arma con las variables ATED_DB_* del compose."""
    if url := os.getenv("ATED_DATABASE_URL"):
        return url
    usuario = os.getenv("ATED_DB_USER", "notificaciones")
    host = os.getenv("ATED_DB_HOST", "haproxy")
    puerto = os.getenv("ATED_DB_PORT", "26257")
    base = os.getenv("ATED_DB_NAME", "notificaciones")
    # Desarrollo en modo --insecure: sin contraseña ni TLS (deploy/database/init).
    return f"postgresql://{usuario}@{host}:{puerto}/{base}?sslmode=disable"
