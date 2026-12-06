from __future__ import annotations

from fastapi import FastAPI

from api import rutas
from api.errores import registrar_manejadores
from api.trazabilidad import middleware_traceparent
from application.casos_uso import ConsultarIndicadores, ObtenerEvento, RegistrarEvento
from domain.enriquecimiento import EnriquecedorEvento
from domain.puertos import Enriquecedor, RepositorioEventos
from infrastructure.catalogo_inei import crear_catalogo, crear_geolocalizador
from infrastructure.config import Config
from infrastructure.repositorio_memoria import RepositorioEventosEnMemoria


def crear_app(
    config: Config | None = None,
    repositorio: RepositorioEventos | None = None,
    enriquecedor: Enriquecedor | None = None,
) -> FastAPI:
    config = config or Config.desde_entorno()
    repositorio = repositorio or RepositorioEventosEnMemoria()
    enriquecedor = enriquecedor or EnriquecedorEvento(crear_catalogo(), crear_geolocalizador())

    app = FastAPI(
        title="ATED-Perú · eventos-trazabilidad",
        version=config.version,
        description="Recibe un evento mínimo y deriva datos útiles para la toma de decisiones.",
    )
    app.state.config = config
    app.state.registrar_evento = RegistrarEvento(repositorio, enriquecedor, nodo=config.nodo)
    app.state.obtener_evento = ObtenerEvento(repositorio)
    app.state.consultar_indicadores = ConsultarIndicadores(repositorio)

    app.middleware("http")(middleware_traceparent)
    registrar_manejadores(app)
    app.include_router(rutas.salud)
    app.include_router(rutas.eventos)
    app.include_router(rutas.indicadores)
    return app


app = crear_app()
