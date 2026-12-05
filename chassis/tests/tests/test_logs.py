import json

from conformidad.verificaciones import verificar_logs

LINEA_OK = {
    "timestamp": "2026-12-04T21:15:30.123Z",
    "level": "INFO",
    "service": "padron-ciudadano",
    "version": "0.1.0",
    "node": "nodo-1",
    "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
    "message": "ciudadano consultado",
}


def linea(**cambios):
    datos = {**LINEA_OK, **cambios}
    return json.dumps({k: v for k, v in datos.items() if v is not None})


def test_logs_conformes():
    resultado = verificar_logs([linea(), linea(level="ERROR"), ""])
    assert resultado.ok
    assert resultado.aspecto == "logs"
    assert "2 líneas" in resultado.detalle


def test_logs_aceptan_offset_utc_explicito():
    assert verificar_logs([linea(timestamp="2026-12-04T21:15:30+00:00")]).ok


def test_logs_sin_lineas_no_son_conformes():
    assert not verificar_logs(["", "   "]).ok


def test_logs_falla_si_una_linea_no_es_json():
    resultado = verificar_logs([linea(), "Iniciando servidor en el puerto 8082"])
    assert not resultado.ok
    assert "línea 2" in resultado.detalle


def test_logs_lista_campos_faltantes():
    resultado = verificar_logs([linea(node=None, trace_id=None)])
    assert not resultado.ok
    assert "node" in resultado.detalle
    assert "trace_id" in resultado.detalle


def test_logs_falla_con_nivel_desconocido():
    resultado = verificar_logs([linea(level="info")])
    assert not resultado.ok
    assert "level" in resultado.detalle


def test_logs_falla_si_el_timestamp_no_es_utc():
    resultado = verificar_logs([linea(timestamp="2026-12-04T16:15:30-05:00")])
    assert not resultado.ok
    assert "UTC" in resultado.detalle


def test_logs_falla_si_el_timestamp_no_es_iso():
    assert not verificar_logs([linea(timestamp="04/12/2026 21:15")]).ok


def test_logs_falla_si_el_trace_id_no_es_w3c():
    assert not verificar_logs([linea(trace_id="abc")]).ok


def test_logs_resume_cuando_hay_muchas_lineas_malas():
    resultado = verificar_logs(["texto"] * 10)
    assert not resultado.ok
    assert "10 líneas no cumplen" in resultado.detalle
