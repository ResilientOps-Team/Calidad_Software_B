from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Request, status

from api.esquemas import EventoCrear, EventoRespuesta, Salud
from application.casos_uso import ObtenerEvento, RegistrarEvento

salud = APIRouter(tags=["salud"])
eventos = APIRouter(prefix="/api/v1/eventos", tags=["eventos"])


@salud.get("/health", response_model=Salud)
def health(request: Request) -> Salud:
    config = request.app.state.config
    return Salud(status="UP", service=config.service_name, version=config.version, node=config.nodo)


@salud.get("/ready", response_model=Salud)
def ready(request: Request) -> Salud:
    # TODO(EVT-09/EVT-10): verificar BD y broker.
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
