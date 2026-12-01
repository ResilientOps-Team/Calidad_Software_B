from __future__ import annotations

import pytest

from domain.campana import CriteriosSegmentacion, EstadoCampana
from domain.errores import CampanaInvalida
from domain.planificar import PlanificarCampana
from tests.fakes import PadronFake, ProductorFake


@pytest.fixture
def padron_fresas() -> PadronFake:
    return PadronFake(
        [
            ProductorFake("1", "fresa", "LA LIBERTAD", "a@x.com"),
            ProductorFake("2", "fresa", "AREQUIPA", "b@x.com"),
            ProductorFake("3", "fresa", "PUNO", "c@x.com"),
            ProductorFake("4", "cafe", "LA LIBERTAD", "d@x.com"),
            ProductorFake("5", "fresa", "LA LIBERTAD", "e@x.com"),
        ]
    )


def test_crear_borrador_estima_total_con_padron_mock(padron_fresas: PadronFake) -> None:
    planificar = PlanificarCampana(padron_fresas)
    criterios = CriteriosSegmentacion(
        cultivo="fresa", regiones=("LA LIBERTAD", "AREQUIPA")
    )

    campana = planificar.crear_borrador(
        nombre="Fresas para Japón",
        plantilla="Su lote fue seleccionado",
        criterios=criterios,
        trace_id="t1",
    )

    assert campana.estado is EstadoCampana.BORRADOR
    assert campana.total == 3  # ids 1, 2 y 5
    assert campana.trace_id == "t1"
    assert padron_fresas.consultas == 1


def test_preparar_envio_pasa_a_en_cola(padron_fresas: PadronFake) -> None:
    planificar = PlanificarCampana(padron_fresas)
    criterios = CriteriosSegmentacion(cultivo="fresa", regiones=("AREQUIPA",))
    campana = planificar.crear_borrador(
        nombre="Arequipa", plantilla="hola", criterios=criterios
    )

    planificar.preparar_envio(campana)

    assert campana.estado is EstadoCampana.EN_COLA
    assert campana.total == 1
    assert campana.enviados == 0


def test_preparar_envio_sin_productores_falla(padron_fresas: PadronFake) -> None:
    planificar = PlanificarCampana(padron_fresas)
    criterios = CriteriosSegmentacion(cultivo="fresa", regiones=("CUSCO",))
    campana = planificar.crear_borrador(
        nombre="Vacia", plantilla="hola", criterios=criterios
    )

    with pytest.raises(CampanaInvalida, match="no hay productores"):
        planificar.preparar_envio(campana)


def test_listar_productores_paginado(padron_fresas: PadronFake) -> None:
    pagina = padron_fresas.listar_productores(
        cultivo="fresa",
        regiones=("LA LIBERTAD", "AREQUIPA"),
        pagina=1,
        tamano=2,
    )

    assert len(pagina) == 2
    assert {p.id for p in pagina} == {"1", "2"}
