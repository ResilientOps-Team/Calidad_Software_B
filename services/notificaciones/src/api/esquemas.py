from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from domain.campana import Campana, EstadoCampana


class Salud(BaseModel):
    status: str
    service: str
    version: str
    node: str


class CriteriosSegmentacion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cultivo: str = Field(min_length=1, examples=["fresa"])
    regiones: list[str] = Field(
        min_length=1,
        examples=[["LA LIBERTAD", "AREQUIPA"]],
    )


class CampanaCrear(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(min_length=1, examples=["Fresas para Japón"])
    plantilla: str = Field(
        min_length=1,
        examples=["Estimado productor, su lote de fresa fue seleccionado para exportación."],
    )
    criterios: CriteriosSegmentacion


class CampanaRespuesta(BaseModel):
    id: str
    nombre: str
    estado: EstadoCampana
    total: int = 0
    enviados: int = 0
    fallidos: int = 0
    mensajes_por_segundo: float = 0.0
    trace_id: str | None = None

    @classmethod
    def desde_dominio(cls, campana: Campana, *, ahora: datetime | None = None) -> CampanaRespuesta:
        return cls(
            id=str(campana.id),
            nombre=campana.nombre,
            estado=campana.estado,
            total=campana.total,
            enviados=campana.enviados,
            fallidos=campana.fallidos,
            mensajes_por_segundo=campana.mensajes_por_segundo(ahora=ahora),
            trace_id=campana.trace_id,
        )
