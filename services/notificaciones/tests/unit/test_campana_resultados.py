"""`registrar_resultados`: aplica varios envíos de una vez (volcado por lotes del worker)."""

from __future__ import annotations

import pytest

from domain.campana import Campana, CriteriosSegmentacion, EstadoCampana
from domain.errores import CampanaInvalida, TransicionInvalida


def _enviando(total: int = 10) -> Campana:
    campana = Campana.crear(
        nombre="Demo",
        plantilla="hola",
        criterios=CriteriosSegmentacion(cultivo="fresa", regiones=("PUNO",)),
    )
    campana.encolar(total)
    campana.iniciar_envio()
    return campana


def test_suma_varios_envios_de_una_vez() -> None:
    campana = _enviando()

    campana.registrar_resultados(enviados=4)

    assert (campana.enviados, campana.fallidos) == (4, 0)
    assert campana.estado is EstadoCampana.ENVIANDO


def test_suma_envios_y_fallos_juntos() -> None:
    campana = _enviando()

    campana.registrar_resultados(enviados=3, fallidos=2)

    assert (campana.enviados, campana.fallidos) == (3, 2)


def test_se_completa_al_llegar_al_total() -> None:
    campana = _enviando(total=10)

    campana.registrar_resultados(enviados=10)

    assert campana.estado is EstadoCampana.COMPLETADA
    assert campana.finalizada_en is not None


def test_si_todo_falla_queda_fallida() -> None:
    campana = _enviando(total=3)

    campana.registrar_resultados(fallidos=3)

    assert campana.estado is EstadoCampana.FALLIDA


def test_en_varios_lotes_llega_al_mismo_resultado_que_uno_a_uno() -> None:
    por_lotes, uno_a_uno = _enviando(total=7), _enviando(total=7)

    for lote in (3, 3, 1):
        por_lotes.registrar_resultados(enviados=lote)
    for _ in range(7):
        uno_a_uno.registrar_envio()

    assert (por_lotes.enviados, por_lotes.estado) == (uno_a_uno.enviados, uno_a_uno.estado)


def test_lo_que_excede_el_total_se_ignora_por_reentregas() -> None:
    """Con entrega al menos una vez, un mensaje repetido no debe tumbar al worker."""
    campana = _enviando(total=5)

    campana.registrar_resultados(enviados=4)
    campana.registrar_resultados(enviados=3)  # solo cabe 1

    assert campana.enviados == 5
    assert campana.estado is EstadoCampana.COMPLETADA


def test_los_envios_tienen_prioridad_sobre_los_fallos_al_recortar() -> None:
    campana = _enviando(total=5)

    campana.registrar_resultados(enviados=4, fallidos=4)  # solo cabe 1 más

    assert (campana.enviados, campana.fallidos) == (4, 1)


def test_solo_se_registra_en_estado_enviando() -> None:
    campana = _enviando()
    campana.registrar_resultados(enviados=10)  # completada

    with pytest.raises(TransicionInvalida):
        campana.registrar_resultados(enviados=1)


@pytest.mark.parametrize(("enviados", "fallidos"), [(-1, 0), (0, -1)])
def test_no_admite_cantidades_negativas(enviados: int, fallidos: int) -> None:
    with pytest.raises(CampanaInvalida):
        _enviando().registrar_resultados(enviados=enviados, fallidos=fallidos)
