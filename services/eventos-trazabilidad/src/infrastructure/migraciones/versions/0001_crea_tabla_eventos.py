# pylint: disable=invalid-name,no-member  # nombres que exige Alembic
"""Crea la tabla eventos con la entrada, los datos derivados y sus índices (EVT-09).

Revision ID: 0001
Revises:
Create Date: 2026-12-06
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "eventos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("registrado_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("trace_id", sa.String(), nullable=False),
        sa.Column("nodo", sa.String(), nullable=False),
        sa.Column("tipo", sa.String(), nullable=False),
        sa.Column("medicamento", sa.String(), nullable=False),
        sa.Column("profesional_id", sa.String(), nullable=False),
        sa.Column("especialidad", sa.String(), nullable=False),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lon", sa.Float(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("timestamp_desfase_min", sa.Integer(), nullable=False),
        sa.Column("ubigeo", sa.String(), nullable=True),
        sa.Column("ubigeo_departamento", sa.String(), nullable=True),
        sa.Column("ubigeo_provincia", sa.String(), nullable=True),
        sa.Column("distrito", sa.String(), nullable=True),
        sa.Column("provincia", sa.String(), nullable=True),
        sa.Column("region", sa.String(), nullable=True),
        sa.Column("macro_region", sa.String(), nullable=True),
        sa.Column("fecha_local", sa.String(), nullable=True),
        sa.Column("hora_local", sa.String(), nullable=True),
        sa.Column("dia_semana", sa.String(), nullable=True),
        sa.Column("es_fin_de_semana", sa.Boolean(), nullable=True),
        sa.Column("turno", sa.String(), nullable=True),
        sa.Column("es_feriado", sa.Boolean(), nullable=True),
        sa.Column("semana_epidemiologica", sa.Integer(), nullable=True),
        sa.Column("anio_epidemiologico", sa.Integer(), nullable=True),
        sa.Column("mes", sa.Integer(), nullable=True),
        sa.Column("trimestre", sa.Integer(), nullable=True),
        sa.Column("periodo", sa.String(), nullable=True),
        sa.Column("dia_del_anio", sa.Integer(), nullable=True),
        sa.Column("es_horario_laboral", sa.Boolean(), nullable=True),
        sa.Column("especialidad_normalizada", sa.String(), nullable=True),
        sa.Column("colegio_profesional", sa.String(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_eventos_region_fecha", "eventos", ["ubigeo_departamento", "fecha_local"])
    op.create_index("ix_eventos_provincia_fecha", "eventos", ["ubigeo_provincia", "fecha_local"])
    op.create_index("ix_eventos_distrito_fecha", "eventos", ["ubigeo", "fecha_local"])
    op.create_index("ix_eventos_registrado_en", "eventos", ["registrado_en"])


def downgrade() -> None:
    op.drop_table("eventos")  # arrastra sus índices
