"""Servicios HTTP de prueba: uno que cumple el chasis y otro que no."""

import json
import re
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

METRICAS = """\
# TYPE http_requests_total counter
http_requests_total{service="servicio-prueba",route="/health",status="200"} 1
# TYPE http_request_duration_seconds histogram
http_request_duration_seconds_bucket{service="servicio-prueba",route="/health",status="200",le="+Inf"} 1
"""


class _Base(BaseHTTPRequestHandler):
    def log_message(self, *args):  # silencia el log de http.server en las pruebas
        pass

    def responder(self, estado, cuerpo, tipo="application/json"):
        datos = cuerpo.encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)


class ServicioConforme(_Base):
    def do_GET(self):
        if self.path == "/health":
            cuerpo = {"status": "UP", "service": "servicio-prueba", "version": "0.1.0", "node": "n1"}
            self.responder(200, json.dumps(cuerpo))
        elif self.path == "/ready":
            self.responder(200, '{"status": "UP"}')
        elif self.path == "/metrics":
            self.responder(200, METRICAS, "text/plain; version=0.0.4")
        else:
            entrante = re.match(r"^00-([0-9a-f]{32})-", self.headers.get("traceparent", ""))
            trace_id = entrante.group(1) if entrante else secrets.token_hex(16)
            problema = {
                "type": "about:blank",
                "title": "Not Found",
                "status": 404,
                "detail": f"No existe {self.path}",
                "trace_id": trace_id,
            }
            self.responder(404, json.dumps(problema), "application/problem+json")


class ServicioNoConforme(_Base):
    def do_GET(self):
        if self.path == "/health":
            self.responder(200, "OK", "text/plain")
        elif self.path == "/metrics":
            self.responder(200, "# sin métricas\n", "text/plain")
        else:
            self.responder(404, "Not Found", "text/plain")


def _levantar(manejador):
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), manejador)
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    return servidor, f"http://127.0.0.1:{servidor.server_address[1]}"


@pytest.fixture
def servicio_conforme():
    servidor, url = _levantar(ServicioConforme)
    yield url
    servidor.shutdown()


@pytest.fixture
def servicio_no_conforme():
    servidor, url = _levantar(ServicioNoConforme)
    yield url
    servidor.shutdown()


@pytest.fixture
def url_sin_servicio():
    servidor, url = _levantar(ServicioConforme)
    servidor.shutdown()
    servidor.server_close()
    return url
