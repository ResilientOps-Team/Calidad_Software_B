"""Pruebas de los endpoints del emisor llamando a la app ASGI directamente."""

import asyncio
import json

import main


def llamar(metodo, ruta, cuerpo=b"", cabeceras=None):
    enviados = []

    async def receive():
        return {"type": "http.request", "body": cuerpo, "more_body": False}

    async def send(mensaje):
        enviados.append(mensaje)

    scope = {
        "type": "http",
        "method": metodo,
        "path": ruta,
        "headers": [(k.lower().encode(), v.encode()) for k, v in (cabeceras or {}).items()],
    }
    asyncio.run(main.app(scope, receive, send))
    inicio, cuerpo_respuesta = enviados
    salida = {k.decode(): v.decode() for k, v in inicio["headers"]}
    return inicio["status"], salida, cuerpo_respuesta["body"].decode()


def pedir_token(rol="funcionario"):
    status, _, cuerpo = llamar("POST", "/auth/token", json.dumps({"usuario": "ana", "rol": rol}).encode())
    assert status == 200
    return json.loads(cuerpo)["access_token"]


def test_health_cumple_el_estandar_del_chasis():
    status, _, cuerpo = llamar("GET", "/health")
    datos = json.loads(cuerpo)
    assert status == 200
    assert datos["status"] == "UP"
    assert {"service", "version", "node"} <= datos.keys()


def test_verificar_sin_token_responde_401_en_formato_rfc_9457():
    status, cabeceras, cuerpo = llamar("GET", "/verificar", cabeceras={"X-Forwarded-Uri": "/api/v1/eventos"})
    problema = json.loads(cuerpo)
    assert status == 401
    assert cabeceras["content-type"] == "application/problem+json"
    assert cabeceras["www-authenticate"].startswith("Bearer")
    assert problema["status"] == 401
    assert problema["instance"] == "/api/v1/eventos"
    assert len(problema["trace_id"]) == 32


def test_verificar_con_token_valido_responde_200_y_pasa_usuario_y_rol():
    token = pedir_token("autoridad")
    status, cabeceras, _ = llamar("GET", "/verificar", cabeceras={"Authorization": f"Bearer {token}"})
    assert status == 200
    assert cabeceras["x-ated-usuario"] == "ana"
    assert cabeceras["x-ated-rol"] == "autoridad"


def test_verificar_con_token_falso_responde_401():
    status, _, _ = llamar("GET", "/verificar", cabeceras={"Authorization": "Bearer a.b.c"})
    assert status == 401


def test_el_trace_id_del_traceparent_se_respeta():
    traza = "4bf92f3577b34da6a3ce929d0e0e4736"
    _, _, cuerpo = llamar("GET", "/verificar", cabeceras={"traceparent": f"00-{traza}-00f067aa0ba902b7-01"})
    assert json.loads(cuerpo)["trace_id"] == traza


def test_token_con_rol_invalido_responde_400():
    status, _, cuerpo = llamar("POST", "/auth/token", json.dumps({"usuario": "ana", "rol": "admin"}).encode())
    assert status == 400
    assert "Rol desconocido" in json.loads(cuerpo)["detail"]


def test_token_con_cuerpo_que_no_es_json_responde_400():
    status, _, _ = llamar("POST", "/auth/token", b"no-es-json")
    assert status == 400


def test_metrics_expone_las_dos_metricas_minimas():
    llamar("GET", "/verificar")
    status, _, cuerpo = llamar("GET", "/metrics")
    assert status == 200
    assert "# TYPE http_requests_total counter" in cuerpo
    assert "# TYPE http_request_duration_seconds histogram" in cuerpo
    assert 'route="/verificar",status="401"' in cuerpo


def test_cada_peticion_deja_un_log_json_con_los_campos_del_estandar(capsys):
    traza = "0af7651916cd43dd8448eb211c80319c"
    llamar("GET", "/verificar", cabeceras={"traceparent": f"00-{traza}-b7ad6b7169203331-01"})
    linea = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert {"timestamp", "level", "service", "version", "node", "trace_id", "message"} <= linea.keys()
    assert linea["trace_id"] == traza
    assert linea["level"] == "INFO"
