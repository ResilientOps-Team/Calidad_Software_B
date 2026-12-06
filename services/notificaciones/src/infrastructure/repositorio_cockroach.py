"""Repositorio de campañas sobre CockroachDB (compatible con PostgreSQL).

Las campañas deben verse desde la API y desde todos los workers, que son procesos distintos.
`modificar` bloquea la fila con `SELECT ... FOR UPDATE` y aplica el cambio de dominio dentro de
la misma transacción, así los contadores no se pisan. CockroachDB puede abortar una transacción
con un error de serialización (40001) bajo contención; en ese caso se reintenta, como indica su
guía, con una espera corta y aleatoria.
"""

from __future__ import annotations

import random
import threading
import time
from collections.abc import Callable
from typing import Any, TypeVar
from uuid import UUID

import psycopg
from psycopg import errors
from psycopg_pool import ConnectionPool

from domain.campana import Campana, CriteriosSegmentacion, EstadoCampana
from domain.errores import CampanaNoEncontrada

T = TypeVar("T")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS campanas (
    id UUID PRIMARY KEY,
    nombre STRING NOT NULL,
    plantilla STRING NOT NULL,
    cultivo STRING NOT NULL,
    regiones STRING[] NOT NULL,
    estado STRING NOT NULL,
    total INT NOT NULL DEFAULT 0,
    enviados INT NOT NULL DEFAULT 0,
    fallidos INT NOT NULL DEFAULT 0,
    iniciada_en TIMESTAMPTZ,
    finalizada_en TIMESTAMPTZ,
    trace_id STRING
)
"""

_COLUMNAS = (
    "id, nombre, plantilla, cultivo, regiones, estado, total, enviados, fallidos, "
    "iniciada_en, finalizada_en, trace_id"
)
_SELECT = f"SELECT {_COLUMNAS} FROM campanas WHERE id = %s"  # noqa: S608  (constante)
_UPSERT = f"""
INSERT INTO campanas ({_COLUMNAS})
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (id) DO UPDATE SET
    nombre = excluded.nombre, plantilla = excluded.plantilla, cultivo = excluded.cultivo,
    regiones = excluded.regiones, estado = excluded.estado, total = excluded.total,
    enviados = excluded.enviados, fallidos = excluded.fallidos,
    iniciada_en = excluded.iniciada_en, finalizada_en = excluded.finalizada_en,
    trace_id = excluded.trace_id
"""  # noqa: S608  (constante)
# Fallos transitorios al arrancar: el esquema puede estar creándose desde otra réplica a la vez.
_REINTENTABLES = (errors.SerializationFailure, errors.OperationalError, errors.DuplicateTable)


def _a_campana(fila: tuple[Any, ...]) -> Campana:
    (id_, nombre, plantilla, cultivo, regiones, estado, total, enviados, fallidos, iniciada,
     finalizada, trace_id) = fila  # fmt: skip
    return Campana(
        nombre=nombre,
        plantilla=plantilla,
        criterios=CriteriosSegmentacion(cultivo=cultivo, regiones=tuple(regiones)),
        id=id_,
        estado=EstadoCampana(estado),
        total=total,
        enviados=enviados,
        fallidos=fallidos,
        iniciada_en=iniciada,
        finalizada_en=finalizada,
        trace_id=trace_id,
    )


def _parametros(campana: Campana) -> tuple[Any, ...]:
    return (
        campana.id,
        campana.nombre,
        campana.plantilla,
        campana.criterios.cultivo,
        list(campana.criterios.regiones),
        campana.estado.value,
        campana.total,
        campana.enviados,
        campana.fallidos,
        campana.iniciada_en,
        campana.finalizada_en,
        campana.trace_id,
    )


class RepositorioCampanasCockroach:
    def __init__(self, url: str, *, max_conexiones: int = 10, reintentos: int = 8) -> None:
        self._url = url
        self._max_conexiones = max_conexiones
        self._reintentos = reintentos
        self._cerrojo = threading.Lock()
        self._pool: ConnectionPool | None = None

    # -- puerto RepositorioCampanas ---------------------------------------------------------

    def guardar(self, campana: Campana) -> None:
        self._transaccion(lambda conexion: conexion.execute(_UPSERT, _parametros(campana)))

    def obtener(self, campana_id: UUID) -> Campana:
        return self._transaccion(lambda conexion: self._leer(conexion, campana_id))

    def modificar(self, campana_id: UUID, cambio: Callable[[Campana], None]) -> Campana:
        def trabajo(conexion: psycopg.Connection[Any]) -> Campana:
            campana = self._leer(conexion, campana_id, bloquear=True)
            cambio(campana)  # si lanza, la transacción se revierte y nada se guarda
            conexion.execute(_UPSERT, _parametros(campana))
            return campana

        return self._transaccion(trabajo)

    def cerrar(self) -> None:
        with self._cerrojo:
            if self._pool is not None:
                self._pool.close()
                self._pool = None

    # -- internos ----------------------------------------------------------------------------

    @staticmethod
    def _leer(
        conexion: psycopg.Connection[Any], campana_id: UUID, *, bloquear: bool = False
    ) -> Campana:
        consulta = _SELECT + (" FOR UPDATE" if bloquear else "")
        fila = conexion.execute(consulta, (campana_id,)).fetchone()
        if fila is None:
            raise CampanaNoEncontrada(f"no existe la campaña {campana_id}")
        return _a_campana(fila)

    def _transaccion(self, trabajo: Callable[[psycopg.Connection[Any]], T]) -> T:
        pool = self._obtener_pool()
        for intento in range(self._reintentos + 1):
            try:
                with pool.connection() as conexion:  # confirma al salir; revierte si hay error
                    return trabajo(conexion)
            except errors.SerializationFailure:
                if intento == self._reintentos:
                    raise
                _esperar(intento)
        raise AssertionError("inalcanzable")  # pragma: no cover

    def _obtener_pool(self) -> ConnectionPool:
        with self._cerrojo:
            if self._pool is None:
                pool = ConnectionPool(
                    self._url, min_size=1, max_size=self._max_conexiones, open=False
                )
                pool.open(wait=True, timeout=30)
                self._crear_esquema(pool)
                self._pool = pool
            return self._pool

    def _crear_esquema(self, pool: ConnectionPool) -> None:
        for intento in range(self._reintentos + 1):
            try:
                with pool.connection() as conexion:
                    conexion.execute(ESQUEMA)
                return
            except _REINTENTABLES:
                if intento == self._reintentos:
                    raise
                _esperar(intento)


def _esperar(intento: int) -> None:
    """Retroceso exponencial con azar, para que los reintentos de varios workers no coincidan."""
    time.sleep(min(0.01 * (1 << intento), 0.5) * (0.5 + random.random()))  # noqa: S311
