from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Request, Response

from api.esquemas import CampanaCrear, CampanaRespuesta, Salud
from api.metricas import TIPO_CONTENIDO_METRICAS
from application.casos_uso import COLA_ENVIOS, CrearCampana, ObtenerCampana
from domain.campana import CriteriosSegmentacion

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


@salud.get("/metrics", response_class=Response)
def metricas(request: Request) -> Response:
    estado = request.app.state
    texto = estado.metricas.exponer() + estado.sli.exponer(
        {COLA_ENVIOS: estado.cola.profundidad(COLA_ENVIOS)},
        {COLA_ENVIOS: estado.cola.profundidad_dlq(COLA_ENVIOS)},
    )
    return Response(texto, media_type=TIPO_CONTENIDO_METRICAS)


@salud.get("/ready", response_model=Salud)
def ready(request: Request) -> Salud:
    return health(request)


@campanas.post("", response_model=CampanaRespuesta, status_code=201)
def crear_campana(cuerpo: CampanaCrear, request: Request) -> CampanaRespuesta:
    caso: CrearCampana = request.app.state.crear_campana
    campana = caso.ejecutar(
        nombre=cuerpo.nombre,
        plantilla=cuerpo.plantilla,
        criterios=CriteriosSegmentacion(
            cultivo=cuerpo.criterios.cultivo,
            regiones=tuple(cuerpo.criterios.regiones),
        ),
        trace_id=request.state.trace_id,
    )
    return CampanaRespuesta.desde_dominio(campana)


@campanas.get("/{campana_id}", response_model=CampanaRespuesta)
def obtener_campana(campana_id: UUID, request: Request) -> CampanaRespuesta:
    caso: ObtenerCampana = request.app.state.obtener_campana
    campana = caso.ejecutar(campana_id)
    return CampanaRespuesta.desde_dominio(campana)
