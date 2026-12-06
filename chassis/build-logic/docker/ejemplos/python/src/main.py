"""App ASGI mínima con GET /health según el estándar del chasis."""

import json
import os

SALUD = {
    "status": "UP",
    "service": os.environ.get("ATED_SERVICE_NAME", "ejemplo-python"),
    "version": "0.1.0",
    "node": os.environ.get("ATED_NODO", "local"),
}


async def app(scope, receive, send):
    if scope["type"] != "http":
        return
    if scope["path"] == "/health":
        status, cuerpo = 200, json.dumps(SALUD).encode()
    else:
        status, cuerpo = 404, b'{"title":"No encontrado","status":404}'
    await send({
        "type": "http.response.start",
        "status": status,
        "headers": [(b"content-type", b"application/json")],
    })
    await send({"type": "http.response.body", "body": cuerpo})
