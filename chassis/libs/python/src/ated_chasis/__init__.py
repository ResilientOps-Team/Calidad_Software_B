"""Librería del chasis de ATED-Perú para servicios Python (EVT-05).

El núcleo solo usa la biblioteca estándar. El adaptador para FastAPI está en
`ated_chasis.adaptador_fastapi` y necesita el extra `fastapi`.
"""

from ated_chasis.config import Config, ErrorDeConfig, IdentidadServicio, leer_config
from ated_chasis.log import FormatoJson, configurar_logs
from ated_chasis.metricas import TIPO_CONTENIDO_METRICAS, Metricas
from ated_chasis.problema import TIPO_CONTENIDO_PROBLEMA, problema
from ated_chasis.salud import Disponibilidad, cuerpo_salud
from ated_chasis.seguridad import ROLES, TokenInvalido, Usuario, emitir_jwt, verificar_jwt
from ated_chasis.traza import Traza, cabeceras_salientes, traza_actual, traza_de_peticion

__all__ = [
    "ROLES",
    "TIPO_CONTENIDO_METRICAS",
    "TIPO_CONTENIDO_PROBLEMA",
    "Config",
    "Disponibilidad",
    "ErrorDeConfig",
    "FormatoJson",
    "IdentidadServicio",
    "Metricas",
    "TokenInvalido",
    "Traza",
    "Usuario",
    "cabeceras_salientes",
    "configurar_logs",
    "cuerpo_salud",
    "emitir_jwt",
    "leer_config",
    "problema",
    "traza_actual",
    "traza_de_peticion",
    "verificar_jwt",
]
