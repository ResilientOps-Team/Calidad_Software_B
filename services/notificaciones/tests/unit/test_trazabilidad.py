from __future__ import annotations

from api.trazabilidad import extraer_trace_id, nuevo_trace_id


def test_extrae_trace_id_valido() -> None:
    assert (
        extraer_trace_id("00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01")
        == "4bf92f3577b34da6a3ce929d0e0e4736"
    )


def test_rechaza_traceparent_invalido() -> None:
    assert extraer_trace_id("invalido") is None
    assert extraer_trace_id("00-" + ("0" * 32) + "-00f067aa0ba902b7-01") is None


def test_nuevo_trace_id_tiene_32_hex() -> None:
    assert len(nuevo_trace_id()) == 32
