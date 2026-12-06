from __future__ import annotations

from fastapi import FastAPI

from api import rutas
from api.errores import registrar_manejadores
from api.metricas import Metricas, middleware_metricas
from api.trazabilidad import middleware_traceparent
from application.casos_uso import ConsultarIndicadores, ObtenerEvento, RegistrarEvento
from domain.enriquecimiento import EnriquecedorEvento
from domain.puertos import Enriquecedor, PublicadorEventos, RepositorioEventos
from infrastructure.catalogo_inei import crear_catalogo, crear_geolocalizador
from infrastructure.config import Config
from infrastructure.fabrica_publicador import crear_publicador
from infrastructure.fabrica_repositorio import crear_repositorio


def crear_app(
    config: Config | None = None,
    repositorio: RepositorioEventos | None = None,
    enriquecedor: Enriquecedor | None = None,
    publicador: PublicadorEventos | None = None,
) -> FastAPI:
    config = config or Config.desde_entorno()
    repositorio = repositorio or crear_repositorio(config)
    publicador = publicador or crear_publicador(config)
    enriquecedor = enriquecedor or EnriquecedorEvento(crear_catalogo(), crear_geolocalizador())

    aplicacion = FastAPI(
        title="ATED-Perú · eventos-trazabilidad",
        version=config.version,
        description="Recibe un evento mínimo y deriva datos útiles para la toma de decisiones.",
    )
    aplicacion.state.config = config
    aplicacion.state.metricas = Metricas(config.service_name)
    aplicacion.state.repositorio = repositorio
    aplicacion.state.publicador = publicador
    aplicacion.state.registrar_evento = RegistrarEvento(
        repositorio, enriquecedor, nodo=config.nodo, publicador=publicador
    )
    aplicacion.state.obtener_evento = ObtenerEvento(repositorio)
    aplicacion.state.consultar_indicadores = ConsultarIndicadores(repositorio)

    aplicacion.middleware("http")(middleware_traceparent)
    # El último middleware registrado es el más externo: cuenta también los errores.
    aplicacion.middleware("http")(middleware_metricas)
    registrar_manejadores(aplicacion)
    aplicacion.include_router(rutas.salud)
    aplicacion.include_router(rutas.eventos)
    aplicacion.include_router(rutas.indicadores)
    return aplicacion


app = crear_app()
