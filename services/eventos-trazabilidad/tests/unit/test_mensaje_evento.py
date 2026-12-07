"""EVT-10: forma del mensaje `evento.registrado` y de su cabecera `traceparent`."""

from __future__ import annotations

import json
import re

from domain.evento import DatosDerivados, Evento, EventoEntrada, MacroRegion, Turno
from infrastructure.mensaje_evento import cuerpo_evento_registrado, nuevo_traceparent

TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"
TRACEPARENT = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-01$")


def _evento(entrada: EventoEntrada) -> Evento:
    return Evento(
        entrada=entrada,
        derivados=DatosDerivados(region="PUNO", macro_region=MacroRegion.SUR, turno=Turno.MANANA),
        trace_id=TRACE,
        nodo="sur",
    )


def test_el_traceparent_lleva_el_trace_id_del_evento() -> None:
    coincidencia = TRACEPARENT.match(nuevo_traceparent(TRACE))

    assert coincidencia is not None
    assert coincidencia.group(1) == TRACE


def test_cada_publicacion_es_un_tramo_nuevo_de_la_misma_traza() -> None:
    primero = TRACEPARENT.match(nuevo_traceparent(TRACE))
    segundo = TRACEPARENT.match(nuevo_traceparent(TRACE))

    assert primero is not None and segundo is not None
    assert primero.group(2) != segundo.group(2)
    assert primero.group(2) != "0" * 16


def test_el_cuerpo_es_el_evento_completo_serializable_a_json(
    entrada_aspirina: EventoEntrada,
) -> None:
    evento = _evento(entrada_aspirina)

    cuerpo = json.loads(json.dumps(cuerpo_evento_registrado(evento)))

    assert cuerpo["id"] == str(evento.id)
    assert cuerpo["trace_id"] == TRACE
    assert cuerpo["nodo"] == "sur"
    assert cuerpo["registrado_en"] == evento.registrado_en.isoformat()
    assert cuerpo["entrada"]["tipo"] == "administracion_medicamento"
    assert cuerpo["entrada"]["timestamp"] == "2026-11-30T09:15:00-05:00"
    assert cuerpo["derivados"]["region"] == "PUNO"
    assert cuerpo["derivados"]["macro_region"] == "sur"
    assert cuerpo["derivados"]["turno"] == "manana"
    assert cuerpo["derivados"]["distrito"] is None
