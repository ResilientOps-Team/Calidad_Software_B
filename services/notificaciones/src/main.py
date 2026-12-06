from __future__ import annotations

from fastapi import FastAPI

from api import rutas
from api.errores import registrar_manejadores
from api.metricas import Metricas, middleware_metricas
from api.trazabilidad import middleware_traceparent
from application.casos_uso import CrearCampana, ObtenerCampana
from infrastructure.cola_memoria import ColaEnMemoria
from infrastructure.config import Config
from infrastructure.padron_memoria import PadronEnMemoria
from infrastructure.repositorio_memoria import RepositorioCampanasEnMemoria
from infrastructure.sli import SliEntrega


def crear_app(
    config: Config | None = None,
    *,
    padron: PadronEnMemoria | None = None,
    cola: ColaEnMemoria | None = None,
    repositorio: RepositorioCampanasEnMemoria | None = None,
) -> FastAPI:
    config = config or Config.desde_entorno()
    padron = padron or PadronEnMemoria()
    cola = cola or ColaEnMemoria()
    repositorio = repositorio or RepositorioCampanasEnMemoria()

    aplicacion = FastAPI(
        title="ATED-Perú · notificaciones",
        version=config.version,
        description=(
            "Crea campañas segmentadas, encola un mensaje por destinatario "
            "y reporta avance/throughput de los workers."
        ),
    )
    aplicacion.state.config = config
    aplicacion.state.metricas = Metricas(config.service_name)
    aplicacion.state.sli = SliEntrega(config.service_name)
    aplicacion.state.padron = padron
    aplicacion.state.cola = cola
    aplicacion.state.repositorio = repositorio
    aplicacion.state.crear_campana = CrearCampana(padron, cola, repositorio)
    # NOT-05 activará la consulta real; por ahora sigue el stub.
    aplicacion.state.obtener_campana = ObtenerCampana()

    aplicacion.middleware("http")(middleware_traceparent)
    # El último middleware registrado es el más externo: cuenta también los errores.
    aplicacion.middleware("http")(middleware_metricas)
    registrar_manejadores(aplicacion)
    aplicacion.include_router(rutas.salud)
    aplicacion.include_router(rutas.campanas)
    return aplicacion


app = crear_app()
