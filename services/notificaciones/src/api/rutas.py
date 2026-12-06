from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Request

from api.esquemas import CampanaCrear, CampanaRespuesta, Salud
from application.casos_uso import CrearCampana, ObtenerCampana

salud = APIRouter(tags=["salud"])
campanas = APIRouter(prefix="/api/v1/campanas", tags=["campanas"])


@salud.get("/health", response_model=Salud)
def health(request: Request) -> Salud:
    config = request.app.state.config
    return Salud(
        status="UP",
        service=config.service_name,
        version=config.version,
        node=config.nodo,
    )


@salud.get("/ready", response_model=Salud)
def ready(request: Request) -> Salud:
    # TODO(NOT-04 / PLT-13): verificar broker, SMTP y padrón.
    return health(request)


@campanas.post("", response_model=CampanaRespuesta, status_code=201)
def crear_campana(cuerpo: CampanaCrear, request: Request) -> CampanaRespuesta:
    caso: CrearCampana = request.app.state.crear_campana
    return caso.ejecutar(cuerpo, trace_id=request.state.trace_id)  # type: ignore[return-value]


@campanas.get("/{campana_id}", response_model=CampanaRespuesta)
def obtener_campana(campana_id: UUID, request: Request) -> CampanaRespuesta:
    caso: ObtenerCampana = request.app.state.obtener_campana
    return caso.ejecutar(campana_id)  # type: ignore[return-value]
