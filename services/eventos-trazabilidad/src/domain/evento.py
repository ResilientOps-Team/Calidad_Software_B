from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from domain.errores import EventoInvalido


class TipoEvento(StrEnum):
    ADMINISTRACION_MEDICAMENTO = "administracion_medicamento"
    ATENCION_MEDICA = "atencion_medica"
    VACUNACION = "vacunacion"


class MacroRegion(StrEnum):
    NORTE = "norte"
    CENTRO = "centro"
    SUR = "sur"


class Turno(StrEnum):
    MANANA = "manana"
    TARDE = "tarde"
    NOCHE = "noche"


@dataclass(frozen=True)
class EventoEntrada:
    tipo: TipoEvento
    medicamento: str
    profesional_id: str
    especialidad: str
    lat: float
    lon: float
    timestamp: datetime

    def __post_init__(self) -> None:
        self._validar_coordenadas()
        self._validar_timestamp()
        self._validar_textos()

    def _validar_coordenadas(self) -> None:
        if not -90.0 <= self.lat <= 90.0:
            raise EventoInvalido(f"Latitud fuera de rango: {self.lat}")
        if not -180.0 <= self.lon <= 180.0:
            raise EventoInvalido(f"Longitud fuera de rango: {self.lon}")

    def _validar_timestamp(self) -> None:
        if self.timestamp.tzinfo is None:
            raise EventoInvalido("El timestamp debe incluir zona horaria")

    def _validar_textos(self) -> None:
        for nombre in ("medicamento", "profesional_id", "especialidad"):
            if not getattr(self, nombre).strip():
                raise EventoInvalido(f"El campo '{nombre}' no puede estar vacío")


@dataclass(frozen=True)
class DatosDerivados:
    ubigeo: str | None = None
    ubigeo_departamento: str | None = None
    ubigeo_provincia: str | None = None
    distrito: str | None = None
    provincia: str | None = None
    region: str | None = None
    macro_region: MacroRegion | None = None
    fecha_local: str | None = None
    hora_local: str | None = None
    dia_semana: str | None = None
    es_fin_de_semana: bool | None = None
    turno: Turno | None = None
    es_feriado: bool | None = None
    semana_epidemiologica: int | None = None
    anio_epidemiologico: int | None = None
    mes: int | None = None
    trimestre: int | None = None
    periodo: str | None = None
    dia_del_anio: int | None = None
    es_horario_laboral: bool | None = None
    especialidad_normalizada: str | None = None
    colegio_profesional: str | None = None


@dataclass(frozen=True)
class Evento:
    entrada: EventoEntrada
    derivados: DatosDerivados
    trace_id: str
    nodo: str
    id: UUID = field(default_factory=uuid4)
    registrado_en: datetime = field(default_factory=lambda: datetime.now(UTC))
