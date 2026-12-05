from __future__ import annotations

from fastapi import FastAPI

from api import rutas
from api.errores import registrar_manejadores
from api.trazabilidad import middleware_traceparent
from application.casos_uso import CrearCampana, ObtenerCampana
from infrastructure.cola_memoria import ColaEnMemoria
from infrastructure.config import Config
from infrastructure.padron_memoria import PadronEnMemoria
from infrastructure.repositorio_memoria import RepositorioCampanasEnMemoria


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

    app = FastAPI(
        title="ATED-Perú · notificaciones",
        version=config.version,
        description=(
            "Crea campañas segmentadas, encola un mensaje por destinatario "
            "y reporta avance/throughput de los workers."
        ),
    )
    app.state.config = config
    app.state.padron = padron
    app.state.cola = cola
    app.state.repositorio = repositorio
    app.state.crear_campana = CrearCampana(padron, cola, repositorio)
    # NOT-05 activará la consulta real; por ahora sigue el stub.
    app.state.obtener_campana = ObtenerCampana()

    app.middleware("http")(middleware_traceparent)
    registrar_manejadores(app)
    app.include_router(rutas.salud)
    app.include_router(rutas.campanas)
    return app


app = crear_app()
