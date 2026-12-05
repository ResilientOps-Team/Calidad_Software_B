import json

from conformidad.http import Respuesta
from conformidad.verificaciones import (
    verificar_error,
    verificar_traceparent_generado,
    verificar_traceparent_reutilizado,
)

TRACE_ID = "4bf92f3577b34da6a3ce929d0e0e4736"
PROBLEM = "application/problem+json"


def problema(estado=404, trace_id=TRACE_ID, tipo=PROBLEM, **cambios):
    cuerpo = {
        "type": "about:blank",
        "title": "Not Found",
        "status": estado,
        "detail": "La ruta no existe",
        "trace_id": trace_id,
    }
    cuerpo.update(cambios)
    cuerpo = {k: v for k, v in cuerpo.items() if v is not None}
    return Respuesta(estado=estado, cabeceras={"content-type": tipo}, cuerpo=json.dumps(cuerpo))


# ---------- errores RFC 9457 ----------

def test_error_conforme():
    resultado = verificar_error(problema())
    assert resultado.ok
    assert resultado.aspecto == "errores"


def test_error_acepta_charset_en_el_content_type():
    assert verificar_error(problema(tipo=PROBLEM + "; charset=utf-8")).ok


def test_error_falla_si_la_ruta_inexistente_no_da_404():
    resultado = verificar_error(problema(estado=200))
    assert not resultado.ok
    assert "404" in resultado.detalle


def test_error_falla_si_el_content_type_no_es_problem_json():
    resultado = verificar_error(problema(tipo="application/json"))
    assert not resultado.ok
    assert "problem+json" in resultado.detalle


def test_error_falla_si_el_cuerpo_no_es_json():
    respuesta = Respuesta(estado=404, cabeceras={"content-type": PROBLEM}, cuerpo="Not Found")
    assert not verificar_error(respuesta).ok


def test_error_lista_los_campos_que_faltan():
    resultado = verificar_error(problema(detail=None, trace_id=None))
    assert not resultado.ok
    assert "detail" in resultado.detalle
    assert "trace_id" in resultado.detalle


def test_error_falla_si_status_del_cuerpo_no_coincide():
    resultado = verificar_error(problema(status="404"))
    assert not resultado.ok
    assert "status" in resultado.detalle


# ---------- traceparent ----------

def test_traceparent_reutilizado_por_el_cuerpo_del_error():
    assert verificar_traceparent_reutilizado(problema(), TRACE_ID).ok


def test_traceparent_reutilizado_por_la_cabecera_de_respuesta():
    respuesta = Respuesta(
        estado=404,
        cabeceras={"traceparent": f"00-{TRACE_ID}-00f067aa0ba902b7-01"},
        cuerpo="",
    )
    assert verificar_traceparent_reutilizado(respuesta, TRACE_ID).ok


def test_traceparent_falla_si_cambia_el_trace_id():
    resultado = verificar_traceparent_reutilizado(problema(trace_id="a" * 32), TRACE_ID)
    assert not resultado.ok
    assert TRACE_ID in resultado.detalle


def test_traceparent_generado_cuando_no_llega():
    resultado = verificar_traceparent_generado(problema(trace_id="0af7651916cd43dd8448eb211c80319c"))
    assert resultado.ok


def test_traceparent_generado_falla_si_no_hay_trace_id():
    respuesta = Respuesta(estado=404, cabeceras={}, cuerpo="")
    assert not verificar_traceparent_generado(respuesta).ok


def test_traceparent_generado_falla_con_formato_invalido():
    assert not verificar_traceparent_generado(problema(trace_id="123-no-hex")).ok


def test_traceparent_generado_falla_si_es_todo_ceros():
    assert not verificar_traceparent_generado(problema(trace_id="0" * 32)).ok
