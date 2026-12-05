from conformidad.http import Respuesta
from conformidad.verificaciones import verificar_health, verificar_metricas, verificar_ready

HEALTH_OK = '{"status": "UP", "service": "motor-coincidencias", "version": "0.1.0", "node": "nodo-1"}'


def respuesta(estado=200, cuerpo="", segundos=0.01, cabeceras=None):
    return Respuesta(estado=estado, cabeceras=cabeceras or {}, cuerpo=cuerpo, segundos=segundos)


# ---------- /health ----------

def test_health_conforme():
    resultado = verificar_health(respuesta(cuerpo=HEALTH_OK))
    assert resultado.ok
    assert resultado.aspecto == "health"


def test_health_falla_si_el_codigo_no_es_200():
    resultado = verificar_health(respuesta(estado=500, cuerpo=HEALTH_OK))
    assert not resultado.ok
    assert "500" in resultado.detalle


def test_health_falla_si_tarda_200_ms_o_mas():
    resultado = verificar_health(respuesta(cuerpo=HEALTH_OK, segundos=0.2))
    assert not resultado.ok
    assert "200 ms" in resultado.detalle


def test_health_falla_si_el_cuerpo_no_es_json():
    resultado = verificar_health(respuesta(cuerpo="OK"))
    assert not resultado.ok
    assert "JSON" in resultado.detalle


def test_health_falla_si_status_no_es_up():
    cuerpo = HEALTH_OK.replace('"UP"', '"DOWN"')
    assert not verificar_health(respuesta(cuerpo=cuerpo)).ok


def test_health_lista_los_campos_que_faltan():
    resultado = verificar_health(respuesta(cuerpo='{"status": "UP", "service": "motor"}'))
    assert not resultado.ok
    assert "version" in resultado.detalle
    assert "node" in resultado.detalle


def test_health_falla_si_un_campo_esta_vacio():
    cuerpo = HEALTH_OK.replace('"nodo-1"', '""')
    assert not verificar_health(respuesta(cuerpo=cuerpo)).ok


# ---------- /ready ----------

def test_ready_200_es_conforme():
    assert verificar_ready(respuesta(estado=200)).ok


def test_ready_503_es_conforme_e_informa_dependencias_caidas():
    resultado = verificar_ready(respuesta(estado=503))
    assert resultado.ok
    assert "503" in resultado.detalle


def test_ready_otro_codigo_no_es_conforme():
    resultado = verificar_ready(respuesta(estado=404))
    assert not resultado.ok
    assert "404" in resultado.detalle


# ---------- /metrics ----------

METRICAS_OK = """\
# HELP http_requests_total Peticiones HTTP atendidas
# TYPE http_requests_total counter
http_requests_total{service="motor-coincidencias",route="/health",status="200"} 3
# HELP http_request_duration_seconds Duración de las peticiones
# TYPE http_request_duration_seconds histogram
http_request_duration_seconds_bucket{service="motor-coincidencias",route="/health",status="200",le="0.1"} 3
http_request_duration_seconds_bucket{service="motor-coincidencias",route="/health",status="200",le="+Inf"} 3
http_request_duration_seconds_sum{service="motor-coincidencias",route="/health",status="200"} 0.012
http_request_duration_seconds_count{service="motor-coincidencias",route="/health",status="200"} 3
"""


def test_metricas_conformes():
    resultado = verificar_metricas(respuesta(cuerpo=METRICAS_OK))
    assert resultado.ok
    assert resultado.aspecto == "metricas"


def test_metricas_falla_si_el_codigo_no_es_200():
    assert not verificar_metricas(respuesta(estado=404, cuerpo=METRICAS_OK)).ok


def test_metricas_falla_si_falta_el_contador():
    sin_contador = "\n".join(
        linea for linea in METRICAS_OK.splitlines() if "http_requests_total" not in linea
    )
    resultado = verificar_metricas(respuesta(cuerpo=sin_contador))
    assert not resultado.ok
    assert "http_requests_total" in resultado.detalle


def test_metricas_falla_si_la_duracion_no_es_histograma():
    como_gauge = METRICAS_OK.replace(
        "# TYPE http_request_duration_seconds histogram",
        "# TYPE http_request_duration_seconds gauge",
    )
    resultado = verificar_metricas(respuesta(cuerpo=como_gauge))
    assert not resultado.ok
    assert "histograma" in resultado.detalle


def test_metricas_falla_si_falta_una_etiqueta():
    sin_route = METRICAS_OK.replace('route="/health",', "")
    resultado = verificar_metricas(respuesta(cuerpo=sin_route))
    assert not resultado.ok
    assert "route" in resultado.detalle


def test_metricas_acepta_etiquetas_extra_y_comillas_escapadas():
    extra = METRICAS_OK.replace(
        'route="/health"', 'route="/api/v1/\\"x\\"",method="GET"'
    )
    assert verificar_metricas(respuesta(cuerpo=extra)).ok
