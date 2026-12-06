"""Proveedor mínimo para probar la verificación de pacts (PLT-17).

Con PROVEEDOR_ROTO=1 renombra el campo `mensaje` a `texto`: un cambio incompatible que el
pact del consumidor debe detectar.
"""

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

PUERTO = int(os.environ.get("PORT", "8099"))
CAMPO = "texto" if os.environ.get("PROVEEDOR_ROTO") == "1" else "mensaje"


class Manejador(BaseHTTPRequestHandler):
    def do_GET(self):
        ruta = urlparse(self.path)
        if ruta.path == "/health":
            self._responder(200, {"status": "UP"})
        elif ruta.path == "/api/v1/saludo":
            nombre = parse_qs(ruta.query).get("nombre", ["mundo"])[0]
            self._responder(200, {CAMPO: f"Hola, {nombre}"})
        else:
            self._responder(404, {"title": "Not Found"})

    def _responder(self, estado, cuerpo):
        datos = json.dumps(cuerpo).encode()
        self.send_response(estado)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def log_message(self, formato, *args):
        pass


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", PUERTO), Manejador).serve_forever()