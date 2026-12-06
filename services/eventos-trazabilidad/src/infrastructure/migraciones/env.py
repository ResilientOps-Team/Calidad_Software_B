"""Entorno de Alembic: toma la URL de la configuración del servicio (ATED_*)."""

# `alembic.context` es un proxy que Alembic llena al ejecutar este archivo.
# pylint: disable=no-member

from __future__ import annotations

from alembic import context
from sqlalchemy import create_engine, pool

from infrastructure.config import Config, url_sqlalchemy
from infrastructure.tablas import metadata

configuracion = context.config


def _url() -> str:
    # `infrastructure.migrar` la fija; con la CLI de alembic se lee del entorno.
    return url_sqlalchemy(
        configuracion.get_main_option("sqlalchemy.url") or Config.desde_entorno().db_url
    )


def migrar_sin_conexion() -> None:
    """`alembic upgrade head --sql`: genera el SQL sin conectarse."""
    context.configure(url=_url(), target_metadata=metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def migrar_conectado() -> None:
    motor = create_engine(_url(), poolclass=pool.NullPool)
    try:
        with motor.connect() as conexion:
            context.configure(connection=conexion, target_metadata=metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        motor.dispose()


if context.is_offline_mode():
    migrar_sin_conexion()
else:
    migrar_conectado()
