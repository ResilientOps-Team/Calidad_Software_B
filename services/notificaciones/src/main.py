from __future__ import annotations

from fastapi import FastAPI

from api import rutas
from api.errores import registrar_manejadores
from api.trazabilidad import middleware_traceparent
from infrastructure.config import Config


def crear_app(config: Config | None = None) -> FastAPI:
    config = config or Config.desde_entorno()

    app = FastAPI(
        title="ATED-Perú · notificaciones",
        version=config.version,
        description="Campañas de notificación masiva a productores, con avance y throughput.",
    )
    app.state.config = config

    app.middleware("http")(middleware_traceparent)
    registrar_manejadores(app)
    app.include_router(rutas.salud)
    app.include_router(rutas.campanas)
    return app


app = crear_app()
