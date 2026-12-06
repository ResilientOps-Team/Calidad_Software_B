"""Pasos HTTP genéricos del arnés E2E (PLT-16).

Con estos pasos cada grupo escribe sus escenarios E2E solo en Gherkin, sin Python:

    Dado que soy un usuario con rol "funcionario"
    Cuando envío un POST a "/api/v1/eventos" con:
      \"\"\"
      {"tipo": "administracion_medicamento", ...}
      \"\"\"
    Entonces la respuesta tiene el código 201
    Y el campo "derivados.region" vale "PUNO"
    Y guardo el campo "id" como "evento"
    Cuando envío un GET a "/api/v1/eventos/{evento}"

Las rutas y los cuerpos aceptan {variable} con los valores guardados antes.
Los caminos de campo usan puntos y números para listas: "indicadores.0.nombre".
"""

from __future__ import annotations

import json
import mimetypes
import secrets
import time
from pathlib import Path

import requests
from behave import given, step, then, when

DATOS = Path(__file__).resolve().parents[2] / "datos"


def _texto(context, plantilla: str) -> str:
    """Reemplaza solo {variable} guardadas; deja intactas las llaves del JSON y otras plantillas."""
    for nombre, valor in context.variables.items():
        plantilla = plantilla.replace("{" + nombre + "}", valor)
    return plantilla


def _cabeceras(context) -> dict[str, str]:
    traza = secrets.token_hex(16)
    context.traceparent = f"00-{traza}-{secrets.token_hex(8)}-01"
    context.trace_id = traza
    cabeceras = {"traceparent": context.traceparent}
    if not context.sin_token:
        valor = context.token(context.rol)
        if valor:
            cabeceras["Authorization"] = f"Bearer {valor}"
    return cabeceras


def _pedir(context, metodo: str, ruta: str, **kwargs) -> requests.Response:
    url = context.base_url + _texto(context, ruta)
    context.respuesta = requests.request(metodo, url, headers=_cabeceras(context), timeout=30, **kwargs)
    return context.respuesta


def _json(context):
    try:
        return context.respuesta.json()
    except ValueError as error:
        raise AssertionError(f"La respuesta no es JSON: {context.respuesta.text[:300]}") from error


def _campo(datos, camino: str):
    actual = datos
    for parte in camino.split("."):
        if isinstance(actual, list):
            actual = actual[int(parte)]
        elif isinstance(actual, dict) and parte in actual:
            actual = actual[parte]
        else:
            raise AssertionError(f'No existe el campo "{camino}" (falló en "{parte}")')
    return actual


def _como_texto(valor) -> str:
    if isinstance(valor, bool):
        return "true" if valor else "false"
    return str(valor)


def _detalle(context) -> str:
    return f"{context.respuesta.request.method} {context.respuesta.url} → {context.respuesta.status_code}: " \
           f"{context.respuesta.text[:400]}"


# --------------------------------------------------------------------------- Dado
@given('que soy un usuario con rol "{rol}"')
def paso_rol(context, rol):
    context.rol = rol
    context.sin_token = False


@given("que no envío token")
def paso_sin_token(context):
    context.sin_token = True


@given('que guardo "{valor}" como "{nombre}"')
def paso_guardar_valor(context, valor, nombre):
    context.variables[nombre] = _texto(context, valor)


# --------------------------------------------------------------------------- Cuando
@when('envío un {metodo} a "{ruta}" con')
def paso_peticion_con_cuerpo(context, metodo, ruta):
    cuerpo = json.loads(_texto(context, context.text)) if context.text else None
    _pedir(context, metodo.upper(), ruta, json=cuerpo)


@when('envío un {metodo} a "{ruta}"')
def paso_peticion(context, metodo, ruta):
    _pedir(context, metodo.upper(), ruta)


@when('envío el archivo "{archivo}" a "{ruta}" en el campo "{campo}"')
def paso_archivo(context, archivo, ruta, campo):
    ruta_archivo = DATOS / archivo
    tipo = mimetypes.guess_type(ruta_archivo.name)[0] or "application/octet-stream"
    with ruta_archivo.open("rb") as contenido:
        _pedir(context, "POST", ruta, files={campo: (ruta_archivo.name, contenido, tipo)})


@when('espero hasta {segundos:d} segundos a que el campo "{camino}" de "{ruta}" valga "{esperado}"')
def paso_esperar(context, segundos, camino, ruta, esperado):
    limite = time.monotonic() + segundos
    ultimo = None
    while time.monotonic() < limite:
        _pedir(context, "GET", ruta)
        if context.respuesta.status_code == 200:
            try:
                ultimo = _como_texto(_campo(_json(context), camino))
            except AssertionError:
                ultimo = None
            if ultimo == _texto(context, esperado):
                return
        time.sleep(1)
    raise AssertionError(f'"{camino}" no llegó a "{esperado}" en {segundos} s (último valor: {ultimo})')


# --------------------------------------------------------------------------- Entonces
@then("la respuesta tiene el código {codigo:d}")
def paso_codigo(context, codigo):
    assert context.respuesta.status_code == codigo, _detalle(context)


@then('el campo "{camino}" vale "{esperado}"')
def paso_campo_vale(context, camino, esperado):
    valor = _como_texto(_campo(_json(context), camino))
    assert valor == _texto(context, esperado), f'"{camino}" vale "{valor}", se esperaba "{esperado}"'


@then('el campo "{camino}" vale {numero:d}')
def paso_campo_numero(context, camino, numero):
    valor = _campo(_json(context), camino)
    assert valor == numero, f'"{camino}" vale {valor}, se esperaba {numero}'


@then('el campo "{camino}" existe')
def paso_campo_existe(context, camino):
    _campo(_json(context), camino)


@then('el campo "{camino}" tiene al menos {cantidad:d} elementos')
def paso_campo_cantidad(context, camino, cantidad):
    valor = _campo(_json(context), camino)
    assert len(valor) >= cantidad, f'"{camino}" tiene {len(valor)} elementos, se esperaban al menos {cantidad}'


@then('la lista "{camino}" tiene un elemento con "{clave}" igual a "{valor}"')
def paso_lista_contiene(context, camino, clave, valor):
    lista = _campo(_json(context), camino)
    esperado = _texto(context, valor)
    assert any(_como_texto(elemento.get(clave)) == esperado for elemento in lista), \
        f'Ningún elemento de "{camino}" tiene {clave} = "{esperado}"'


@step('guardo el campo "{camino}" como "{nombre}"')
def paso_guardar_campo(context, camino, nombre):
    context.variables[nombre] = _como_texto(_campo(_json(context), camino))


@then("la respuesta es un problema RFC 9457")
def paso_problema(context):
    tipo = context.respuesta.headers.get("content-type", "")
    assert tipo.startswith("application/problem+json"), f"Content-Type: {tipo}"
    datos = _json(context)
    for clave in ("title", "status"):
        assert clave in datos, f'Falta "{clave}" en el problema: {datos}'


@then("la respuesta conserva el trace_id que envié")
def paso_traza(context):
    """Según chassis/cross-cutting/tracing/ESTANDAR.md el trace_id se devuelve en los errores
    (campo `trace_id` del problema RFC 9457); en otras respuestas puede venir en `traceparent`."""
    cabecera = context.respuesta.headers.get("traceparent", "")
    try:
        en_cuerpo = _json(context).get("trace_id") == context.trace_id
    except (AssertionError, AttributeError):
        en_cuerpo = False
    assert en_cuerpo or context.trace_id in cabecera, \
        f"El trace_id {context.trace_id} no aparece en el campo trace_id ni en la cabecera traceparent"
