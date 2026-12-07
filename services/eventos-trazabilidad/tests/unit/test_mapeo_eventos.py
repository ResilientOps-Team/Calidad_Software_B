"""EVT-09: un evento se convierte en una fila de la tabla `eventos` y vuelve sin perder nada.

Estas pruebas no necesitan base de datos; el viaje real a CockroachDB está en
tests/integracion/test_repositorio_cockroach.py.
"""

from __future__ import annotations

from dataclasses import fields, replace
from datetime import UTC, timedelta

from domain.enriquecimiento import EnriquecedorEvento
from domain.evento import DatosDerivados, Evento, EventoEntrada
from infrastructure.catalogo_inei import crear_catalogo, crear_geolocalizador
from infrastructure.repositorio_cockroach import a_evento, a_fila
from infrastructure.tablas import eventos


def _evento(entrada: EventoEntrada) -> Evento:
    enriquecedor = EnriquecedorEvento(crear_catalogo(), crear_geolocalizador())
    return Evento(
        entrada=entrada,
        derivados=enriquecedor.derivar(entrada),
        trace_id="4bf92f3577b34da6a3ce929d0e0e4736",
        nodo="sur",
    )


def test_ida_y_vuelta_conserva_todos_los_campos(entrada_aspirina: EventoEntrada) -> None:
    evento = _evento(entrada_aspirina)

    assert a_evento(a_fila(evento)) == evento


def test_conserva_la_zona_horaria_original_aunque_la_base_devuelva_utc(
    entrada_aspirina: EventoEntrada,
) -> None:
    evento = _evento(entrada_aspirina)
    fila = a_fila(evento)
    fila["timestamp"] = fila["timestamp"].astimezone(UTC)  # TIMESTAMPTZ se lee en UTC

    recuperado = a_evento(fila)

    assert recuperado.entrada.timestamp == entrada_aspirina.timestamp
    assert recuperado.entrada.timestamp.utcoffset() == timedelta(hours=-5)


def test_un_evento_sin_datos_derivados_guarda_nulos(entrada_aspirina: EventoEntrada) -> None:
    evento = replace(_evento(entrada_aspirina), derivados=DatosDerivados())

    fila = a_fila(evento)

    assert fila["region"] is None
    assert fila["turno"] is None
    assert a_evento(fila) == evento


def test_los_enums_se_guardan_como_texto(entrada_aspirina: EventoEntrada) -> None:
    fila = a_fila(_evento(entrada_aspirina))

    assert fila["tipo"] == "administracion_medicamento"
    assert fila["macro_region"] == "sur"
    assert fila["turno"] == "manana"


def test_la_tabla_tiene_una_columna_por_cada_dato_del_evento() -> None:
    esperadas = (
        {f.name for f in fields(EventoEntrada)}
        | {f.name for f in fields(DatosDerivados)}
        | {"id", "registrado_en", "trace_id", "nodo", "timestamp_desfase_min"}
    )

    assert set(eventos.c.keys()) == esperadas
