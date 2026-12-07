"""Servidor HTTP mínimo con `GET /metrics` para el proceso del worker (EVT-18).

El worker corre aparte de la API (servicio `notificaciones-worker`, con varias réplicas), así que
la API no ve sus SLIs. Cada réplica expone los suyos y Prometheus los suma.
"""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from infrastructure.sli import SliEntrega

TIPO_CONTENIDO = "text/plain; version=0.0.4; charset=utf-8"


class ServidorMetricas:
    def __init__(self, sli: SliEntrega, *, puerto: int, host: str = "0.0.0.0") -> None:  # noqa: S104
        self._servidor = ThreadingHTTPServer((host, puerto), self._manejador(sli))
        self._hilo = threading.Thread(target=self._servidor.serve_forever, daemon=True)

    @property
    def puerto(self) -> int:
        return int(self._servidor.server_address[1])

    def iniciar(self) -> None:
        self._hilo.start()

    def detener(self) -> None:
        self._servidor.shutdown()
        self._servidor.server_close()
        self._hilo.join(timeout=2)

    @staticmethod
    def _manejador(sli: SliEntrega) -> type[BaseHTTPRequestHandler]:
        class Manejador(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802  # pylint: disable=invalid-name
                if self.path != "/metrics":
                    self.send_error(404)
                    return
                cuerpo = sli.exponer({}, {}).encode()
                self.send_response(200)
                self.send_header("Content-Type", TIPO_CONTENIDO)
                self.send_header("Content-Length", str(len(cuerpo)))
                self.end_headers()
                self.wfile.write(cuerpo)

            def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                return  # sin una línea de log por cada scrape de Prometheus

        return Manejador
