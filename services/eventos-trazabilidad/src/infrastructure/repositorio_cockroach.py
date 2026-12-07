"""Repositorio de eventos sobre CockroachDB con SQLAlchemy (EVT-09).

Las escrituras van dentro de `run_transaction` de sqlalchemy-cockroachdb, que reintenta cuando
CockroachDB aborta una transacción por contención (error de serialización 40001), como indica su
guía. El motor no se conecta hasta el primer uso: la app arranca aunque la base aún no responda y
`/ready` lo informa.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, fields
from datetime import timedelta, timezone
from enum import Enum
from typing import Any
from uuid import UUID

from sqlalchemy import Connection, create_engine, insert, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy_cockroachdb import run_transaction

from domain.evento import DatosDerivados, Evento, EventoEntrada, MacroRegion, TipoEvento, Turno
from infrastructure.tablas import eventos

TIEMPO_CONEXION_S = 5
_CAMPOS_ENTRADA = tuple(f.name for f in fields(EventoEntrada))
_CAMPOS_DERIVADOS = tuple(f.name for f in fields(DatosDerivados))


def a_fila(evento: Evento) -> dict[str, Any]:
    """Evento de dominio → valores de las columnas de `eventos`."""
    desfase = evento.entrada.timestamp.utcoffset() or timedelta(0)
    fila: dict[str, Any] = {
        "id": evento.id,
        "registrado_en": evento.registrado_en,
        "trace_id": evento.trace_id,
        "nodo": evento.nodo,
        "timestamp_desfase_min": int(desfase.total_seconds() // 60),
    }
    for campo, valor in (asdict(evento.entrada) | asdict(evento.derivados)).items():
        fila[campo] = valor.value if isinstance(valor, Enum) else valor
    return fila


def a_evento(fila: Mapping[Any, Any]) -> Evento:
    """Fila de `eventos` → evento de dominio, con la zona horaria con la que llegó."""
    zona = timezone(timedelta(minutes=fila["timestamp_desfase_min"]))
    entrada: dict[str, Any] = {campo: fila[campo] for campo in _CAMPOS_ENTRADA}
    entrada["tipo"] = TipoEvento(entrada["tipo"])
    entrada["timestamp"] = entrada["timestamp"].astimezone(zona)

    derivados: dict[str, Any] = {campo: fila[campo] for campo in _CAMPOS_DERIVADOS}
    if derivados["macro_region"] is not None:
        derivados["macro_region"] = MacroRegion(derivados["macro_region"])
    if derivados["turno"] is not None:
        derivados["turno"] = Turno(derivados["turno"])

    return Evento(
        entrada=EventoEntrada(**entrada),
        derivados=DatosDerivados(**derivados),
        trace_id=fila["trace_id"],
        nodo=fila["nodo"],
        id=fila["id"],
        registrado_en=fila["registrado_en"],
    )


class RepositorioEventosCockroach:
    def __init__(self, url: str, *, max_conexiones: int = 10) -> None:
        self._motor = create_engine(
            url,
            pool_size=max_conexiones,
            pool_pre_ping=True,  # descarta conexiones cortadas por HAProxy o un nodo caído
            # Sin límite, /ready se colgaría si el host de la base no contesta.
            connect_args={"connect_timeout": TIEMPO_CONEXION_S},
        )

    # -- puerto RepositorioEventos ---------------------------------------------------------

    def guardar(self, evento: Evento) -> None:
        fila = a_fila(evento)

        def escribir(conexion: Connection) -> None:
            conexion.execute(insert(eventos).values(**fila))

        run_transaction(self._motor, escribir)

    def obtener(self, evento_id: UUID) -> Evento | None:
        with self._motor.connect() as conexion:
            consulta = select(eventos).where(eventos.c.id == evento_id)
            fila = conexion.execute(consulta).mappings().first()
        return None if fila is None else a_evento(fila)

    def listar(self) -> list[Evento]:
        consulta = select(eventos).order_by(eventos.c.registrado_en, eventos.c.id)
        with self._motor.connect() as conexion:
            return [a_evento(fila) for fila in conexion.execute(consulta).mappings()]

    def disponible(self) -> bool:
        try:
            with self._motor.connect() as conexion:
                conexion.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return False
        return True

    # -- ciclo de vida ---------------------------------------------------------------------

    def cerrar(self) -> None:
        self._motor.dispose()
