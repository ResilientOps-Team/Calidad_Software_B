"""Enriquecimiento de eventos: "detrás de una aspirina hay veinte datos"."""

from __future__ import annotations

from domain.calendario import MomentoLocal
from domain.evento import DatosDerivados, EventoEntrada
from domain.puertos import Geolocalizador
from domain.ubigeo import CatalogoUbigeo, Ubicacion, UbigeoDesconocido


class EnriquecedorEvento:
    def __init__(self, catalogo: CatalogoUbigeo, geolocalizador: Geolocalizador) -> None:
        self._catalogo = catalogo
        self._geolocalizador = geolocalizador

    def derivar(self, entrada: EventoEntrada) -> DatosDerivados:
        ubicacion = self._ubicar(entrada.lat, entrada.lon)
        momento = MomentoLocal.desde(entrada.timestamp)
        return DatosDerivados(
            ubigeo=ubicacion.ubigeo if ubicacion else None,
            distrito=ubicacion.distrito if ubicacion else None,
            provincia=ubicacion.provincia if ubicacion else None,
            region=ubicacion.region if ubicacion else None,
            macro_region=ubicacion.macro_region if ubicacion else None,
            fecha_local=momento.fecha.isoformat(),
            hora_local=momento.hora,
            dia_semana=momento.dia_semana,
            es_fin_de_semana=momento.es_fin_de_semana,
            turno=momento.turno,
            es_feriado=momento.es_feriado,
            semana_epidemiologica=momento.semana_epidemiologica,
            anio_epidemiologico=momento.anio_epidemiologico,
            mes=momento.mes,
            trimestre=momento.trimestre,
        )

    def _ubicar(self, lat: float, lon: float) -> Ubicacion | None:
        ubigeo = self._geolocalizador.ubigeo_de(lat, lon)
        if ubigeo is None:
            return None
        try:
            return self._catalogo.resolver(ubigeo)
        except UbigeoDesconocido:
            return None
