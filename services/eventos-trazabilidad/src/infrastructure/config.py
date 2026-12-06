from __future__ import annotations

import os
from dataclasses import dataclass

DIALECTO = "cockroachdb+psycopg"
# Esquemas que se reciben en ATED_DATABASE_URL y se traducen al dialecto de CockroachDB.
_ESQUEMAS_EQUIVALENTES = ("postgresql://", "postgres://", "cockroachdb://")


@dataclass(frozen=True)
class Config:
    service_name: str
    version: str
    nodo: str
    repositorio: str = "memoria"  # 'memoria' o 'cockroach' (EVT-09)
    db_url: str = ""
    publicador: str = "memoria"  # 'memoria' o 'rabbitmq' (EVT-10)
    rabbitmq_url: str = ""

    @classmethod
    def desde_entorno(cls) -> Config:
        return cls(
            service_name=os.getenv("ATED_SERVICE_NAME", "eventos-trazabilidad"),
            version=os.getenv("ATED_SERVICE_VERSION", "0.1.0"),
            nodo=os.getenv("ATED_NODO", "centro"),
            repositorio=os.getenv("ATED_REPOSITORIO", "memoria"),
            db_url=_url_base_de_datos(),
            publicador=os.getenv("ATED_PUBLICADOR", "memoria"),
            rabbitmq_url=os.getenv("ATED_RABBITMQ_URL", "amqp://guest:guest@rabbitmq:5672/"),
        )


def url_sqlalchemy(url: str) -> str:
    """Traduce `postgresql://...` (y similares) al dialecto SQLAlchemy de CockroachDB."""
    for esquema in _ESQUEMAS_EQUIVALENTES:
        if url.startswith(esquema):
            return f"{DIALECTO}://{url.removeprefix(esquema)}"
    return url


def _url_base_de_datos() -> str:
    """`ATED_DATABASE_URL` si existe; si no, se arma con las variables ATED_DB_* del compose."""
    if url := os.getenv("ATED_DATABASE_URL"):
        return url_sqlalchemy(url)
    usuario = os.getenv("ATED_DB_USER", "eventos")
    host = os.getenv("ATED_DB_HOST", "haproxy")
    puerto = os.getenv("ATED_DB_PORT", "26257")
    base = os.getenv("ATED_DB_NAME", "eventos")
    # Desarrollo en modo --insecure: sin contraseña ni TLS (deploy/database/init).
    return f"{DIALECTO}://{usuario}@{host}:{puerto}/{base}?sslmode=disable"
