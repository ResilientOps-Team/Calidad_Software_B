import json

from conformidad.linea_log import validar_linea

LINEA_OK = {
    "timestamp": "2026-12-04T21:15:30.123Z",
    "level": "INFO",
    "service": "padron-ciudadano",
    "version": "0.1.0",
    "node": "centro",
    "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
    "message": "ciudadano consultado",
}


def linea(**cambios):
    datos = {**LINEA_OK, **cambios}
    return json.dumps({k: v for k, v in datos.items() if v is not None})


def test_linea_valida_no_tiene_problemas():
    assert validar_linea(linea()) == []