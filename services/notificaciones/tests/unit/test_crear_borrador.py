from __future__ import annotations

from tests.fakes import PadronFake, ProductorFake

from application.casos_uso import CrearBorradorCampana
from domain.campana import CriteriosSegmentacion, EstadoCampana
from domain.planificar import PlanificarCampana


def test_caso_de_uso_crear_borrador() -> None:
    padron = PadronFake(
        [ProductorFake("1", "fresa", "LA LIBERTAD", "a@x.com")]
    )
    caso = CrearBorradorCampana(PlanificarCampana(padron))

    campana = caso.ejecutar(
        nombre="Campaña",
        plantilla="mensaje",
        criterios=CriteriosSegmentacion(cultivo="fresa", regiones=("LA LIBERTAD",)),
        trace_id="xyz",
    )

    assert campana.estado is EstadoCampana.BORRADOR
    assert campana.total == 1
    assert campana.trace_id == "xyz"
