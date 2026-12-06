from __future__ import annotations

from typing import Any

from behave import given, then, when
from behave.runner import Context


@given("que el servicio de eventos con trazabilidad está disponible")
def servicio_disponible(context: Context) -> None:
    assert context.cliente.get("/health").json()["status"] == "UP"


@when(
    'registro una atención con "{medicamento}" en las coordenadas {lat:g}, {lon:g} el "{momento}"'
)
def registrar_atencion(
    context: Context, medicamento: str, lat: float, lon: float, momento: str
) -> None:
    cuerpo = {
        "tipo": "atencion_medica",
        "medicamento": medicamento,
        "profesional_id": "CMP-012345",
        "especialidad": "Medicina General",
        "lat": lat,
        "lon": lon,
        "timestamp": momento,
    }
    respuesta = context.cliente.post("/api/v1/eventos", json=cuerpo)
    assert respuesta.status_code == 201, respuesta.text
    context.ultimo_evento = respuesta.json()


def _derivados(context: Context) -> dict[str, Any]:
    derivados: dict[str, Any] = context.ultimo_evento["derivados"]
    return derivados


@then('el evento queda ubicado en el distrito "{distrito}" de la región "{region}"')
def evento_ubicado(context: Context, distrito: str, region: str) -> None:
    d = _derivados(context)
    assert (d["distrito"], d["region"]) == (distrito, region), d


@then("el evento trae al menos {minimo:d} datos derivados")
def evento_con_datos(context: Context, minimo: int) -> None:
    completos = [k for k, v in _derivados(context).items() if v is not None]
    assert len(completos) >= minimo, completos


@then('el evento queda en el turno "{turno}"')
def evento_en_turno(context: Context, turno: str) -> None:
    assert _derivados(context)["turno"] == turno


def _total_para(context: Context, nivel: str, nombre: str, desde: str | None) -> int:
    params = {"nivel": nivel} | ({"desde": desde} if desde else {})
    respuesta = context.cliente.get("/api/v1/indicadores", params=params)
    assert respuesta.status_code == 200, respuesta.text
    totales = {i["nombre"]: i["total_eventos"] for i in respuesta.json()["indicadores"]}
    return int(totales.get(nombre, 0))


@then('los indicadores por "{nivel}" muestran {total:d} evento para "{nombre}"')
@then('los indicadores por "{nivel}" muestran {total:d} eventos para "{nombre}"')
def indicadores_muestran(context: Context, nivel: str, total: int, nombre: str) -> None:
    assert _total_para(context, nivel, nombre, desde=None) == total


@then('desde "{desde}" los indicadores por "{nivel}" muestran {total:d} evento para "{nombre}"')
@then('desde "{desde}" los indicadores por "{nivel}" muestran {total:d} eventos para "{nombre}"')
def indicadores_desde_muestran(
    context: Context, nivel: str, desde: str, total: int, nombre: str
) -> None:
    assert _total_para(context, nivel, nombre, desde=desde) == total
