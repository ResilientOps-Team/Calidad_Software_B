"""Hooks de Behave del arnés E2E (PLT-16).

- Espera a que el gateway responda antes de empezar.
- Obtiene tokens de desarrollo por rol (PLT-15) si el gateway los emite.
- Salta los escenarios cuyo servicio aún no está levantado (etiqueta @requiere-<servicio>),
  así la suite crece sola a medida que cada grupo suma su servicio al compose.
"""

from __future__ import annotations

import os
import time

import requests

# Puerto de /health de cada servicio en el host (sección 2.6 de la arquitectura).
SERVICIOS = {
    "padron": ("padron-ciudadano", 8081),
    "motor": ("motor-coincidencias", 8082),
    "eventos": ("eventos-trazabilidad", 8083),
    "notificaciones": ("notificaciones", 8084),
    "tablero": ("app-tablero", 8090),
}


def _salud(url: str) -> bool:
    try:
        return requests.get(url, timeout=3).status_code == 200
    except requests.RequestException:
        return False


def before_all(context):
    context.base_url = os.environ.get("ATED_E2E_URL", "http://localhost:8080").rstrip("/")
    context.host_servicios = os.environ.get("ATED_E2E_HOST", "localhost")
    espera = int(os.environ.get("ATED_E2E_ESPERA", "120"))

    ping = os.environ.get("ATED_E2E_PING", f"{context.base_url}/ping")
    limite = time.monotonic() + espera
    while not _salud(ping):
        if time.monotonic() > limite:
            raise RuntimeError(f"El gateway no respondió en {ping} tras {espera} s: ¿está levantado el compose?")
        time.sleep(2)

    context.disponibles = {
        clave
        for clave, (_, puerto) in SERVICIOS.items()
        if _salud(f"http://{context.host_servicios}:{puerto}/health")
    }
    context.tokens = {}
    context.emite_tokens = _probar_emisor(context)
    context.token = lambda rol: token(context, rol)

    print(f"Gateway: {context.base_url}")
    print(f"Servicios levantados: {', '.join(sorted(context.disponibles)) or 'ninguno'}")
    print(f"Tokens de desarrollo: {'sí' if context.emite_tokens else 'no (se envían peticiones sin token)'}")


def _probar_emisor(context) -> bool:
    try:
        respuesta = requests.post(
            f"{context.base_url}/auth/token", json={"usuario": "e2e", "rol": "operador"}, timeout=5
        )
    except requests.RequestException:
        return False
    if respuesta.status_code != 200:
        return False
    context.tokens["operador"] = respuesta.json()["access_token"]
    return True


def token(context, rol: str) -> str | None:
    """Token de desarrollo para un rol, o None si el gateway no emite tokens."""
    if not context.emite_tokens:
        return None
    if rol not in context.tokens:
        respuesta = requests.post(f"{context.base_url}/auth/token", json={"usuario": f"e2e-{rol}", "rol": rol}, timeout=5)
        respuesta.raise_for_status()
        context.tokens[rol] = respuesta.json()["access_token"]
    return context.tokens[rol]


def _faltantes(context, etiquetas) -> list[str]:
    faltan = []
    for etiqueta in etiquetas:
        if etiqueta == "requiere-autenticacion" and not context.emite_tokens:
            faltan.append("autenticación del gateway (PLT-15)")
        elif etiqueta.startswith("requiere-"):
            clave = etiqueta.removeprefix("requiere-")
            if clave in SERVICIOS and clave not in context.disponibles:
                faltan.append(SERVICIOS[clave][0])
    return faltan


def before_scenario(context, scenario):
    faltan = _faltantes(context, scenario.effective_tags)
    if faltan:
        scenario.skip(f"aún no está levantado: {', '.join(faltan)}")
        return
    context.variables = {}
    context.rol = "operador"
    context.sin_token = False
    context.respuesta = None
    context.traceparent = None
