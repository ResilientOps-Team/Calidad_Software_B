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


def test_linea_que_no_es_json_se_rechaza():
    assert validar_linea("Iniciando servidor en el puerto 8082") == ["no es un objeto JSON"]


def test_json_que_no_es_un_objeto_se_rechaza():
    assert validar_linea("[1, 2, 3]") == ["no es un objeto JSON"]

    
def test_linea_sin_un_campo_obligatorio_se_rechaza():
    assert validar_linea(linea(trace_id=None)) == ["faltan trace_id"]


def test_linea_sin_varios_campos_los_nombra_en_orden():
    assert validar_linea(linea(node=None, message=None)) == ["faltan node, message"]


def test_level_fuera_de_la_lista_se_rechaza():
    assert validar_linea(linea(level="TRACE")) == ["level 'TRACE' no es DEBUG/INFO/WARN/ERROR"]


def test_level_en_minuscula_se_rechaza():
    assert validar_linea(linea(level="info")) == ["level 'info' no es DEBUG/INFO/WARN/ERROR"]    


def test_timestamp_que_no_es_iso_8601_se_rechaza():
    assert validar_linea(linea(timestamp="ayer por la tarde")) == ["timestamp no es ISO-8601"]


def test_timestamp_con_otra_zona_horaria_se_rechaza():
    assert validar_linea(linea(timestamp="2026-12-04T16:15:30-05:00")) == [
        "timestamp no está en UTC"
    ]


def test_timestamp_sin_zona_horaria_se_rechaza():
    assert validar_linea(linea(timestamp="2026-12-04T21:15:30")) == ["timestamp no está en UTC"]


def test_timestamp_utc_con_offset_explicito_es_valido():
    assert validar_linea(linea(timestamp="2026-12-04T21:15:30+00:00")) == []


def test_trace_id_corto_se_rechaza():
    assert validar_linea(linea(trace_id="4bf92f35")) == [
        "trace_id no tiene 32 caracteres hexadecimales"
    ]


def test_trace_id_en_mayuscula_se_rechaza():
    assert validar_linea(linea(trace_id="4BF92F3577B34DA6A3CE929D0E0E4736")) == [
        "trace_id no tiene 32 caracteres hexadecimales"
    ]


def test_trace_id_vacio_se_rechaza():
    assert validar_linea(linea(trace_id="")) == ["trace_id no tiene 32 caracteres hexadecimales"]