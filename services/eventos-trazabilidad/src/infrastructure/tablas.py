"""Esquema de la base de eventos (EVT-09).

Es la referencia del código; las migraciones de Alembic (`infrastructure/migraciones`) son las que
crean y cambian la base. `tests/integracion/test_migraciones.py` falla si ambos divergen.

Cada dato derivado es una columna propia (y no un JSON) para que los indicadores puedan agregarse
en SQL por región, provincia o distrito.
"""

from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    Uuid,
)

metadata = MetaData()

eventos = Table(
    "eventos",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("registrado_en", DateTime(timezone=True), nullable=False),
    Column("trace_id", String, nullable=False),
    Column("nodo", String, nullable=False),
    # Entrada (los 7 campos que envía el cliente)
    Column("tipo", String, nullable=False),
    Column("medicamento", String, nullable=False),
    Column("profesional_id", String, nullable=False),
    Column("especialidad", String, nullable=False),
    Column("lat", Float, nullable=False),
    Column("lon", Float, nullable=False),
    Column("timestamp", DateTime(timezone=True), nullable=False),
    # TIMESTAMPTZ guarda el instante, no la zona: se conserva para devolver el evento tal cual.
    Column("timestamp_desfase_min", Integer, nullable=False),
    # Datos derivados (EVT-06)
    Column("ubigeo", String),
    Column("ubigeo_departamento", String),
    Column("ubigeo_provincia", String),
    Column("distrito", String),
    Column("provincia", String),
    Column("region", String),
    Column("macro_region", String),
    Column("fecha_local", String),
    Column("hora_local", String),
    Column("dia_semana", String),
    Column("es_fin_de_semana", Boolean),
    Column("turno", String),
    Column("es_feriado", Boolean),
    Column("semana_epidemiologica", Integer),
    Column("anio_epidemiologico", Integer),
    Column("mes", Integer),
    Column("trimestre", Integer),
    Column("periodo", String),
    Column("dia_del_anio", Integer),
    Column("es_horario_laboral", Boolean),
    Column("especialidad_normalizada", String),
    Column("colegio_profesional", String),
    # Los indicadores filtran por nivel geográfico y por fecha local (EVT-08).
    Index("ix_eventos_region_fecha", "ubigeo_departamento", "fecha_local"),
    Index("ix_eventos_provincia_fecha", "ubigeo_provincia", "fecha_local"),
    Index("ix_eventos_distrito_fecha", "ubigeo", "fecha_local"),
    Index("ix_eventos_registrado_en", "registrado_en"),
)
