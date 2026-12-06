from __future__ import annotations

import pytest

from api.trazabilidad import extraer_trace_id, nuevo_trace_id

TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"


def test_extrae_trace_id_de_traceparent_valido() -> None:
    assert extraer_trace_id(f"00-{TRACE}-00f067aa0ba902b7-01") == TRACE


@pytest.mark.parametrize(
    "cabecera",
    [None, "", "basura", f"00-{TRACE}-corto-01", f"00-{'0' * 32}-00f067aa0ba902b7-01"],
)
def test_traceparent_invalido_devuelve_none(cabecera: str | None) -> None:
    assert extraer_trace_id(cabecera) is None


def test_nuevo_trace_id_tiene_32_hex() -> None:
    trace_id = nuevo_trace_id()
    assert len(trace_id) == 32
    int(trace_id, 16)
