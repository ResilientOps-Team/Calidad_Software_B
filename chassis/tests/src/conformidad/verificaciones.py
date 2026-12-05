"""Reglas de conformidad: cada función evalúa una respuesta del servicio y da un Resultado."""

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from conformidad.http import Respuesta

LIMITE_HEALTH_SEGUNDOS = 0.2
CAMPOS_HEALTH = ("status", "service", "version", "node")
ETIQUETAS_METRICAS = ("service", "route", "status")


@dataclass(frozen=True)
class Resultado:
    aspecto: str
    ok: bool
    detalle: str


def verificar_health(respuesta: Respuesta) -> Resultado:
    problemas = []
    if respuesta.estado != 200:
        problemas.append(f"código {respuesta.estado}, se esperaba 200")
    if respuesta.segundos >= LIMITE_HEALTH_SEGUNDOS:
        problemas.append(f"tardó {respuesta.segundos * 1000:.0f} ms (límite: menos de 200 ms)")
    try:
        cuerpo = json.loads(respuesta.cuerpo)
    except json.JSONDecodeError:
        cuerpo = None
    if not isinstance(cuerpo, dict):
        problemas.append("el cuerpo no es un objeto JSON")
    else:
        faltan = [c for c in CAMPOS_HEALTH if not isinstance(cuerpo.get(c), str) or not cuerpo[c]]
        if faltan:
            problemas.append("faltan o están vacíos: " + ", ".join(faltan))
        elif cuerpo["status"] != "UP":
            problemas.append(f'status es "{cuerpo["status"]}", se esperaba "UP"')
    if problemas:
        return Resultado("health", False, "; ".join(problemas))
    return Resultado("health", True, f"200 en {respuesta.segundos * 1000:.0f} ms")


def verificar_ready(respuesta: Respuesta) -> Resultado:
    if respuesta.estado == 200:
        return Resultado("ready", True, "200: dependencias disponibles")
    if respuesta.estado == 503:
        return Resultado("ready", True, "503: alguna dependencia no responde")
    return Resultado("ready", False, f"código {respuesta.estado}, se esperaba 200 o 503")


_MUESTRA = re.compile(r"^([a-zA-Z_:][a-zA-Z0-9_:]*)(?:\{(.*)\})?\s+\S+")
_ETIQUETA = re.compile(r'([a-zA-Z_][a-zA-Z0-9_]*)="(?:[^"\\]|\\.)*"')
_TIPO = re.compile(r"^#\s*TYPE\s+(\S+)\s+(\S+)")


def verificar_metricas(respuesta: Respuesta) -> Resultado:
    if respuesta.estado != 200:
        return Resultado("metricas", False, f"código {respuesta.estado}, se esperaba 200")
    tipos: dict[str, str] = {}
    etiquetas: dict[str, set[str]] = {}
    for linea in respuesta.cuerpo.splitlines():
        tipo = _TIPO.match(linea)
        if tipo:
            tipos[tipo.group(1)] = tipo.group(2)
            continue
        muestra = _MUESTRA.match(linea)
        if muestra:
            nombres = set(_ETIQUETA.findall(muestra.group(2) or ""))
            etiquetas.setdefault(muestra.group(1), set()).update(nombres)

    problemas = []
    requeridas = {
        "http_requests_total": set(ETIQUETAS_METRICAS),
        "http_request_duration_seconds_bucket": {*ETIQUETAS_METRICAS, "le"},
    }
    for nombre, necesarias in requeridas.items():
        if nombre not in etiquetas:
            problemas.append(f"falta {nombre}")
            continue
        faltan = sorted(necesarias - etiquetas[nombre])
        if faltan:
            problemas.append(f"{nombre} sin etiquetas: {', '.join(faltan)}")
    if tipos.get("http_request_duration_seconds") != "histogram":
        problemas.append("http_request_duration_seconds no está declarada como histograma")
    if problemas:
        return Resultado("metricas", False, "; ".join(problemas))
    return Resultado("metricas", True, "contador y histograma con service, route y status")


CAMPOS_PROBLEMA = ("type", "title", "detail", "trace_id")
TIPO_PROBLEMA = "application/problem+json"


def verificar_error(respuesta: Respuesta) -> Resultado:
    problemas = []
    if respuesta.estado != 404:
        problemas.append(f"una ruta inexistente respondió {respuesta.estado}, se esperaba 404")
    tipo = respuesta.cabecera("content-type").split(";")[0].strip().lower()
    if tipo != TIPO_PROBLEMA:
        problemas.append(f"Content-Type es '{tipo or 'vacío'}', se esperaba {TIPO_PROBLEMA}")
    try:
        cuerpo = json.loads(respuesta.cuerpo)
    except json.JSONDecodeError:
        cuerpo = None
    if not isinstance(cuerpo, dict):
        problemas.append("el cuerpo no es un objeto JSON")
    else:
        faltan = [c for c in CAMPOS_PROBLEMA if not isinstance(cuerpo.get(c), str)]
        if faltan:
            problemas.append("faltan campos: " + ", ".join(faltan))
        if cuerpo.get("status") != respuesta.estado or isinstance(cuerpo.get("status"), bool):
            problemas.append("status del cuerpo no es el código HTTP como número")
    if problemas:
        return Resultado("errores", False, "; ".join(problemas))
    return Resultado("errores", True, "404 con Problem Details (RFC 9457) y trace_id")


_TRACE_ID = re.compile(r"^[0-9a-f]{32}$")


def _trace_id_de(respuesta: Respuesta) -> str:
    """trace_id que devolvió el servicio: el del cuerpo del error o el de la cabecera."""
    try:
        cuerpo = json.loads(respuesta.cuerpo)
    except json.JSONDecodeError:
        cuerpo = None
    if isinstance(cuerpo, dict) and isinstance(cuerpo.get("trace_id"), str):
        return cuerpo["trace_id"]
    partes = respuesta.cabecera("traceparent").split("-")
    return partes[1] if len(partes) == 4 else ""


def verificar_traceparent_reutilizado(respuesta: Respuesta, trace_id_enviado: str) -> Resultado:
    aspecto = "traceparent (reutilizado)"
    recibido = _trace_id_de(respuesta)
    if recibido == trace_id_enviado:
        return Resultado(aspecto, True, "respeta el trace-id que llega en traceparent")
    return Resultado(
        aspecto, False, f"se envió {trace_id_enviado} y respondió '{recibido or 'nada'}'"
    )


def verificar_traceparent_generado(respuesta: Respuesta) -> Resultado:
    aspecto = "traceparent (generado)"
    recibido = _trace_id_de(respuesta)
    if not recibido:
        return Resultado(aspecto, False, "sin traceparent de entrada no devolvió ningún trace_id")
    if not _TRACE_ID.match(recibido) or recibido == "0" * 32:
        return Resultado(aspecto, False, f"trace_id '{recibido}' no tiene el formato W3C")
    return Resultado(aspecto, True, "genera un trace-id cuando no llega traceparent")


CAMPOS_LOG = ("timestamp", "level", "service", "version", "node", "trace_id", "message")
NIVELES_LOG = ("DEBUG", "INFO", "WARN", "ERROR")
MAX_ERRORES_MOSTRADOS = 3


def _problemas_de_linea(texto: str) -> list[str]:
    try:
        evento = json.loads(texto)
    except json.JSONDecodeError:
        return ["no es JSON"]
    if not isinstance(evento, dict):
        return ["no es un objeto JSON"]
    faltan = [c for c in CAMPOS_LOG if c not in evento]
    if faltan:
        return ["faltan " + ", ".join(faltan)]
    problemas = []
    if evento["level"] not in NIVELES_LOG:
        problemas.append(f"level '{evento['level']}' no es {'/'.join(NIVELES_LOG)}")
    try:
        instante = datetime.fromisoformat(str(evento["timestamp"]))
    except ValueError:
        problemas.append("timestamp no es ISO-8601")
    else:
        if instante.utcoffset() != timedelta(0):
            problemas.append("timestamp no está en UTC")
    if not _TRACE_ID.match(str(evento["trace_id"])):
        problemas.append("trace_id no tiene 32 caracteres hexadecimales")
    return problemas


def verificar_logs(lineas: Iterable[str]) -> Resultado:
    revisadas = 0
    malas = []
    for numero, texto in enumerate(lineas, start=1):
        if not texto.strip():
            continue
        revisadas += 1
        problemas = _problemas_de_linea(texto)
        if problemas:
            malas.append(f"línea {numero}: {', '.join(problemas)}")
    if revisadas == 0:
        return Resultado("logs", False, "no hay líneas de log que revisar")
    if malas:
        total = len(malas)
        resumen = f"{total} líneas no cumplen" if total > 1 else "1 línea no cumple"
        detalle = "; ".join(malas[:MAX_ERRORES_MOSTRADOS])
        if total > MAX_ERRORES_MOSTRADOS:
            detalle += f"; y {total - MAX_ERRORES_MOSTRADOS} más"
        return Resultado("logs", False, f"{resumen}: {detalle}")
    return Resultado("logs", True, f"{revisadas} líneas JSON con los 7 campos")
