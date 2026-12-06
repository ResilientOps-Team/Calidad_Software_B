from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Request, status

from api.errores import FuncionalidadPendiente
from api.esquemas import Campana, CampanaCrear, Salud

salud = APIRouter(tags=["salud"])
campanas = APIRouter(prefix="/api/v1/campanas", tags=["campanas"])


@salud.get("/health", response_model=Salud)
def health(request: Request) -> Salud:
    config = request.app.state.config
    return Salud(status="UP", service=config.service_name, version=config.version, node=config.nodo)


@salud.get("/ready", response_model=Salud)
def ready(request: Request) -> Salud:
    # TODO(NOT-03/NOT-04): comprobar la base de datos y RabbitMQ; 503 si alguno falla.
    return health(request)


@campanas.post("", response_model=Campana, status_code=status.HTTP_202_ACCEPTED)
def crear_campana(cuerpo: CampanaCrear) -> Campana:
    raise FuncionalidadPendiente("NOT-03")


@campanas.get("/{campana_id}", response_model=Campana)
def obtener_campana(campana_id: UUID) -> Campana:
    raise FuncionalidadPendiente("NOT-05")
