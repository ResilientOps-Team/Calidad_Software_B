from __future__ import annotations

from typing import Any

from domain.calendario import MomentoLocal
from domain.evento import DatosDerivados, EventoEntrada
from domain.profesional import colegio_profesional, normalizar_especialidad
from domain.puertos import Geolocalizador
from domain.ubigeo import CatalogoUbigeo, CodigoUbigeo, Ubicacion, UbigeoDesconocido


def _datos_de_ubicacion(ubicacion: Ubicacion | None) -> dict[str, Any]:
    """Campos geográficos derivados; todos nulos si las coordenadas no caen en el Perú."""
    if ubicacion is None:
        return dict.fromkeys(_CAMPOS_UBICACION)
    codigo = CodigoUbigeo(ubicacion.ubigeo)
    return {
        "ubigeo": ubicacion.ubigeo,
        "ubigeo_departamento": codigo.departamento,
        "ubigeo_provincia": codigo.provincia,
        "distrito": ubicacion.distrito,
        "provincia": ubicacion.provincia,
        "region": ubicacion.region,
        "macro_region": ubicacion.macro_region,
    }


_CAMPOS_UBICACION = (
    "ubigeo",
    "ubigeo_departamento",
    "ubigeo_provincia",
    "distrito",
    "provincia",
    "region",
    "macro_region",
)


class EnriquecedorEvento:
    def __init__(self, catalogo: CatalogoUbigeo, geolocalizador: Geolocalizador) -> None:
        self._catalogo = catalogo
        self._geolocalizador = geolocalizador

    def derivar(self, entrada: EventoEntrada) -> DatosDerivados:
        ubicacion = self._ubicar(entrada.lat, entrada.lon)
        momento = MomentoLocal.desde(entrada.timestamp)
        return DatosDerivados(
            **_datos_de_ubicacion(ubicacion),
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
            periodo=momento.periodo,
            dia_del_anio=momento.dia_del_anio,
            es_horario_laboral=momento.es_horario_laboral,
            especialidad_normalizada=normalizar_especialidad(entrada.especialidad),
            colegio_profesional=colegio_profesional(entrada.profesional_id),
        )

    def _ubicar(self, lat: float, lon: float) -> Ubicacion | None:
        ubigeo = self._geolocalizador.ubigeo_de(lat, lon)
        if ubigeo is None:
            return None
        try:
            return self._catalogo.resolver(ubigeo)
        except UbigeoDesconocido:
            return None
