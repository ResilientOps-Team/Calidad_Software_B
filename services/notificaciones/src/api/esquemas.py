"""Modelos de la API; reflejan `api/openapi.yaml` (tests/contrato lo comprueba)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator

from domain.campana import EstadoCampana
from domain.plantilla import marcadores_desconocidos


class Salud(BaseModel):
    status: str
    service: str
    version: str
    node: str


class Criterios(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cultivo: str | None = Field(default=None, min_length=1, max_length=50, examples=["fresa"])
    region: str | None = Field(default=None, min_length=1, max_length=50,
                               examples=["LA LIBERTAD"])

    @model_validator(mode="before")
    @classmethod
    def _al_menos_un_criterio_y_sin_nulos(cls, datos: Any) -> Any:
        if isinstance(datos, dict):
            if any(v is None for v in datos.values()):
                raise ValueError("Un criterio no puede ser null; omítalo")
            if not datos:
                raise ValueError("Indique al menos un criterio (cultivo o region)")
        return datos


class Mensaje(BaseModel):
    model_config = ConfigDict(extra="forbid")

    asunto: str = Field(min_length=1, max_length=150, examples=["Alerta de helada en {region}"])
    cuerpo: str = Field(min_length=1, max_length=2000)

    @field_validator("asunto", "cuerpo")
    @classmethod
    def _solo_marcadores_conocidos(cls, texto: str) -> str:
        desconocidos = marcadores_desconocidos(texto)
        if desconocidos:
            raise ValueError("Marcador desconocido: " + ", ".join(f"{{{m}}}" for m in desconocidos))
        return texto


class CampanaCrear(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(min_length=1, max_length=120)
    criterios: Criterios
    mensaje: Mensaje


class Avance(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total: int = Field(ge=0)
    enviados: int = Field(ge=0)
    fallidos: int = Field(ge=0)
    pendientes: int = Field(ge=0)
    mensajes_por_segundo: float = Field(ge=0)


class Campana(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    nombre: str
    criterios: Criterios
    mensaje: Mensaje
    estado: EstadoCampana
    avance: Avance
    creada_en: AwareDatetime
    iniciada_en: AwareDatetime | None
    finalizada_en: AwareDatetime | None
    trace_id: str = Field(pattern=r"^[0-9a-f]{32}$")
