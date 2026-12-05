"""Reglas de conformidad: cada función evalúa una respuesta del servicio y da un Resultado."""

import json
import re
from dataclasses import dataclass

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
