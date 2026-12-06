from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from domain.campana import EstadoCampana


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
