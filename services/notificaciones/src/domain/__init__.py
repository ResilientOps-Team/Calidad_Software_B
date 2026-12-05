"""Dominio de notificaciones masivas (ATED-Perú)."""

from domain.campana import Campana, CriteriosSegmentacion, EstadoCampana
from domain.planificar import PlanificarCampana

__all__ = [
    "Campana",
    "CriteriosSegmentacion",
    "EstadoCampana",
    "PlanificarCampana",
]
