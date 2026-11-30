from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from domain.evento import Evento, EventoEntrada, MacroRegion, TipoEvento, Turno
from domain.indicadores import Indicador, NivelGeografico


class EventoCrear(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: TipoEvento
    medicamento: str = Field(min_length=1, examples=["aspirina 100 mg"])
    profesional_id: str = Field(min_length=1, examples=["CMP-012345"])
    especialidad: str = Field(min_length=1, examples=["medicina general"])
    lat: float = Field(ge=-90, le=90, examples=[-15.8402])
    lon: float = Field(ge=-180, le=180, examples=[-70.0219])
    timestamp: AwareDatetime = Field(examples=["2026-11-30T09:15:00-05:00"])

    def a_dominio(self) -> EventoEntrada:
        return EventoEntrada(**self.model_dump())


class DatosDerivadosRespuesta(BaseModel):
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


class EventoRespuesta(BaseModel):
    id: UUID
    trace_id: str
    nodo: str
    registrado_en: datetime
    entrada: EventoCrear
    derivados: DatosDerivadosRespuesta

    @classmethod
    def desde_dominio(cls, evento: Evento) -> EventoRespuesta:
        e = evento.entrada
        return cls(
            id=evento.id,
            trace_id=evento.trace_id,
            nodo=evento.nodo,
            registrado_en=evento.registrado_en,
            entrada=EventoCrear(
                tipo=e.tipo,
                medicamento=e.medicamento,
                profesional_id=e.profesional_id,
                especialidad=e.especialidad,
                lat=e.lat,
                lon=e.lon,
                timestamp=e.timestamp,
            ),
            derivados=DatosDerivadosRespuesta(**vars(evento.derivados)),
        )


class IndicadorRespuesta(BaseModel):
    codigo: str = Field(examples=["21"])
    nombre: str = Field(examples=["PUNO"])
    total_eventos: int
    por_tipo: dict[str, int]
    por_turno: dict[str, int]


class IndicadoresRespuesta(BaseModel):
    nivel: NivelGeografico
    desde: date | None
    indicadores: list[IndicadorRespuesta]

    @classmethod
    def desde_dominio(
        cls, nivel: NivelGeografico, desde: date | None, indicadores: list[Indicador]
    ) -> IndicadoresRespuesta:
        return cls(
            nivel=nivel,
            desde=desde,
            indicadores=[IndicadorRespuesta(**vars(i)) for i in indicadores],
        )


class Salud(BaseModel):
    status: str
    service: str
    version: str
    node: str
