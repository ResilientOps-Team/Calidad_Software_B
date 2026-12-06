from __future__ import annotations

from fastapi import FastAPI

from api import rutas
from api.errores import registrar_manejadores
from api.trazabilidad import middleware_traceparent
from application.casos_uso import CrearCampana, ObtenerCampana
from infrastructure.config import Config


def crear_app(config: Config | None = None) -> FastAPI:
    config = config or Config.desde_entorno()

    app = FastAPI(
        title="ATED-Perú · notificaciones",
        version=config.version,
        description=(
            "Crea campañas segmentadas, encola un mensaje por destinatario "
            "y reporta avance/throughput de los workers."
        ),
    )
    app.state.config = config
    app.state.crear_campana = CrearCampana()
    app.state.obtener_campana = ObtenerCampana()

    app.middleware("http")(middleware_traceparent)
    registrar_manejadores(app)
    app.include_router(rutas.salud)
    app.include_router(rutas.campanas)
    return app


app = crear_app()
