from __future__ import annotations

from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request, Response, status

from api.errores import NoListo
from api.esquemas import EventoCrear, EventoRespuesta, IndicadoresRespuesta, Salud
from api.metricas import TIPO_CONTENIDO_METRICAS
from application.casos_uso import ConsultarIndicadores, ObtenerEvento, RegistrarEvento
from domain.indicadores import NivelGeografico

salud = APIRouter(tags=["salud"])
eventos = APIRouter(prefix="/api/v1/eventos", tags=["eventos"])
indicadores = APIRouter(prefix="/api/v1/indicadores", tags=["indicadores"])


@salud.get("/health", response_model=Salud)
def health(request: Request) -> Salud:
    config = request.app.state.config
    return Salud(status="UP", service=config.service_name, version=config.version, node=config.nodo)


@salud.get("/metrics", response_class=Response)
def metricas(request: Request) -> Response:
    return Response(request.app.state.metricas.exponer(), media_type=TIPO_CONTENIDO_METRICAS)


@salud.get("/ready", response_model=Salud)
def ready(request: Request) -> Salud:
    if not request.app.state.repositorio.disponible():
        raise NoListo("La base de datos de eventos no responde")
    if not request.app.state.publicador.disponible():
        raise NoListo("El broker de mensajes (RabbitMQ) no responde")
    return health(request)


@eventos.post("", response_model=EventoRespuesta, status_code=status.HTTP_201_CREATED)
def registrar_evento(cuerpo: EventoCrear, request: Request) -> EventoRespuesta:
    caso: RegistrarEvento = request.app.state.registrar_evento
    evento = caso.ejecutar(cuerpo.a_dominio(), trace_id=request.state.trace_id)
    return EventoRespuesta.desde_dominio(evento)


@eventos.get("/{evento_id}", response_model=EventoRespuesta)
def obtener_evento(evento_id: UUID, request: Request) -> EventoRespuesta:
    caso: ObtenerEvento = request.app.state.obtener_evento
    return EventoRespuesta.desde_dominio(caso.ejecutar(evento_id))


@indicadores.get("", response_model=IndicadoresRespuesta)
def consultar_indicadores(
    request: Request,
    nivel: Annotated[NivelGeografico, Query(description="Nivel de agregación")] = (
        NivelGeografico.REGION
    ),
    desde: Annotated[date | None, Query(description="Fecha local mínima (inclusive)")] = None,
) -> IndicadoresRespuesta:
    caso: ConsultarIndicadores = request.app.state.consultar_indicadores
    return IndicadoresRespuesta.desde_dominio(nivel, desde, caso.ejecutar(nivel, desde))
