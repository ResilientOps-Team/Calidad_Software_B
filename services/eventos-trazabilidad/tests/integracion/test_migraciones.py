"""EVT-09: las migraciones de Alembic crean el esquema que espera el código.

Cada prueba usa su propia base para no tocar la tabla de las demás pruebas.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Index, create_engine, inspect

from infrastructure.migrar import aplicar_migraciones, configuracion_alembic
from infrastructure.tablas import metadata


def _revision_actual(url: str) -> str | None:
    motor = create_engine(url)
    try:
        with motor.connect() as conexion:
            return MigrationContext.configure(conexion).get_current_revision()
    finally:
        motor.dispose()


def _columnas(indice: Index) -> tuple[str, ...]:
    nombres = []
    for expresion in indice.expressions:
        while hasattr(expresion, "element"):  # `col NULLS FIRST` -> col
            expresion = expresion.element
        nombres.append(getattr(expresion, "name", str(expresion)))
    return tuple(nombres)


def _diferencias_reales(diferencias: list[Any]) -> list[Any]:
    """Descarta el falso positivo de los índices en CockroachDB.

    CockroachDB refleja cada columna de un índice como `col ASC NULLS FIRST` (su orden por
    defecto) y Alembic lo compara como si fuera otro índice: lo quita y lo vuelve a agregar. Si el
    nombre y las columnas coinciden, es el mismo índice.
    """
    planas = [d for grupo in diferencias for d in (grupo if isinstance(grupo, list) else [grupo])]
    quitados = {d[1].name: _columnas(d[1]) for d in planas if d[0] == "remove_index"}
    agregados = {d[1].name: _columnas(d[1]) for d in planas if d[0] == "add_index"}
    iguales = {nombre for nombre, columnas in quitados.items() if agregados.get(nombre) == columnas}
    return [
        d for d in planas if not (d[0] in {"remove_index", "add_index"} and d[1].name in iguales)
    ]


def _tablas(url: str) -> set[str]:
    motor = create_engine(url)
    try:
        return set(inspect(motor).get_table_names())
    finally:
        motor.dispose()


def test_upgrade_crea_la_tabla_y_queda_en_la_ultima_revision(
    nueva_base: Callable[[str], str],
) -> None:
    url = nueva_base("migracion_upgrade")

    aplicar_migraciones(url)

    head = ScriptDirectory.from_config(configuracion_alembic(url)).get_current_head()
    assert _revision_actual(url) == head
    assert "eventos" in _tablas(url)


def test_el_esquema_migrado_coincide_con_las_tablas_del_codigo(
    nueva_base: Callable[[str], str],
) -> None:
    url = nueva_base("migracion_esquema")
    aplicar_migraciones(url)

    motor = create_engine(url)
    try:
        with motor.connect() as conexion:
            diferencias = _diferencias_reales(
                compare_metadata(MigrationContext.configure(conexion), metadata)
            )
    finally:
        motor.dispose()

    assert diferencias == [], "falta una migración: el código y la base no coinciden"


def test_crea_los_indices_que_usan_los_indicadores(nueva_base: Callable[[str], str]) -> None:
    url = nueva_base("migracion_indices")
    aplicar_migraciones(url)

    motor = create_engine(url)
    try:
        indices = {i["name"]: i["column_names"] for i in inspect(motor).get_indexes("eventos")}
    finally:
        motor.dispose()

    assert indices["ix_eventos_region_fecha"] == ["ubigeo_departamento", "fecha_local"]
    assert indices["ix_eventos_provincia_fecha"] == ["ubigeo_provincia", "fecha_local"]
    assert indices["ix_eventos_distrito_fecha"] == ["ubigeo", "fecha_local"]
    assert indices["ix_eventos_registrado_en"] == ["registrado_en"]


def test_aplicar_las_migraciones_dos_veces_no_falla(nueva_base: Callable[[str], str]) -> None:
    url = nueva_base("migracion_idempotente")

    aplicar_migraciones(url)
    aplicar_migraciones(url)  # cada réplica migra al arrancar

    assert "eventos" in _tablas(url)


def test_downgrade_deja_la_base_vacia_y_se_puede_volver_a_subir(
    nueva_base: Callable[[str], str],
) -> None:
    url = nueva_base("migracion_downgrade")
    aplicar_migraciones(url)

    command.downgrade(configuracion_alembic(url), "base")
    assert "eventos" not in _tablas(url)

    aplicar_migraciones(url)
    assert "eventos" in _tablas(url)
