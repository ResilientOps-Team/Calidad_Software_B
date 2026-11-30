"""Datos temporales derivados del timestamp de un evento, en hora de Perú."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from domain.evento import Turno

# Perú no aplica horario de verano: UTC-5 fijo (evita depender de tzdata en Windows).
HORA_PERU = timezone(timedelta(hours=-5), name="America/Lima")

# Jornada laboral de referencia (sector público): 08:00 a 17:00.
_INICIO_JORNADA, _FIN_JORNADA = 8, 17

_DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")

# Feriados nacionales de fecha fija (mes, día). Fuente: D. Leg. 713 y modificatorias
# (incluye 7 jun, 23 jul, 6 ago y 9 dic agregados por leyes recientes).
_FERIADOS_FIJOS: frozenset[tuple[int, int]] = frozenset(
    {
        (1, 1),  # Año Nuevo
        (5, 1),  # Día del Trabajo
        (6, 7),  # Batalla de Arica y Día de la Bandera
        (6, 29),  # San Pedro y San Pablo
        (7, 23),  # Día de la Fuerza Aérea del Perú
        (7, 28),  # Fiestas Patrias
        (7, 29),  # Fiestas Patrias
        (8, 6),  # Batalla de Junín
        (8, 30),  # Santa Rosa de Lima
        (10, 8),  # Combate de Angamos
        (11, 1),  # Todos los Santos
        (12, 8),  # Inmaculada Concepción
        (12, 9),  # Batalla de Ayacucho
        (12, 25),  # Navidad
    }
)


def domingo_de_pascua(anio: int) -> date:
    """Algoritmo anónimo gregoriano (Meeus/Jones/Butcher)."""
    a = anio % 19
    b, c = divmod(anio, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    li = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * li) // 451
    mes, dia = divmod(h + li - 7 * m + 114, 31)
    return date(anio, mes, dia + 1)


def es_feriado(dia: date) -> bool:
    if (dia.month, dia.day) in _FERIADOS_FIJOS:
        return True
    pascua = domingo_de_pascua(dia.year)
    return dia in (pascua - timedelta(days=3), pascua - timedelta(days=2))


def _inicio_anio_epidemiologico(anio: int) -> date:
    """Domingo de la semana que contiene el 4 de enero."""
    cuatro_enero = date(anio, 1, 4)
    return cuatro_enero - timedelta(days=(cuatro_enero.weekday() + 1) % 7)


def semana_epidemiologica(dia: date) -> tuple[int, int]:
    """Devuelve (año epidemiológico, semana) según el calendario MINSA/CDC."""
    anio = dia.year
    if dia >= _inicio_anio_epidemiologico(anio + 1):
        anio += 1
    elif dia < _inicio_anio_epidemiologico(anio):
        anio -= 1
    return anio, (dia - _inicio_anio_epidemiologico(anio)).days // 7 + 1


def turno_para(hora: int) -> Turno:
    """Turnos hospitalarios: mañana 07–13, tarde 13–19, noche 19–07."""
    if 7 <= hora < 13:
        return Turno.MANANA
    if 13 <= hora < 19:
        return Turno.TARDE
    return Turno.NOCHE


@dataclass(frozen=True)
class MomentoLocal:
    fecha: date
    hora: str
    dia_semana: str
    es_fin_de_semana: bool
    turno: Turno
    es_feriado: bool
    anio_epidemiologico: int
    semana_epidemiologica: int
    mes: int
    trimestre: int
    periodo: str
    dia_del_anio: int
    es_horario_laboral: bool

    @classmethod
    def desde(cls, instante: datetime) -> MomentoLocal:
        local = instante.astimezone(HORA_PERU)
        fecha = local.date()
        anio_epi, semana_epi = semana_epidemiologica(fecha)
        fin_de_semana = fecha.weekday() >= 5
        feriado = es_feriado(fecha)
        return cls(
            fecha=fecha,
            hora=local.strftime("%H:%M"),
            dia_semana=_DIAS[fecha.weekday()],
            es_fin_de_semana=fin_de_semana,
            turno=turno_para(local.hour),
            es_feriado=feriado,
            anio_epidemiologico=anio_epi,
            semana_epidemiologica=semana_epi,
            mes=fecha.month,
            trimestre=(fecha.month - 1) // 3 + 1,
            periodo=fecha.strftime("%Y-%m"),
            dia_del_anio=fecha.timetuple().tm_yday,
            es_horario_laboral=(
                not fin_de_semana and not feriado and _INICIO_JORNADA <= local.hour < _FIN_JORNADA
            ),
        )
