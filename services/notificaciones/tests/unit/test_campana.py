from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from domain.campana import Campana, CriteriosSegmentacion, EstadoCampana
from domain.errores import CampanaInvalida, TransicionInvalida


def criterios_fresas() -> CriteriosSegmentacion:
    return CriteriosSegmentacion(cultivo=" Fresa ", regiones=("la libertad", "AREQUIPA", " "))


def test_criterios_normalizan_cultivo_y_regiones() -> None:
    c = criterios_fresas()

    assert c.cultivo == "fresa"
    assert c.regiones == ("LA LIBERTAD", "AREQUIPA")


def test_criterios_sin_region_fallan() -> None:
    with pytest.raises(CampanaInvalida):
        CriteriosSegmentacion(cultivo="fresa", regiones=("  ",))


def test_crear_campana_queda_en_borrador() -> None:
    campana = Campana.crear(
        nombre=" Fresas para Japón ",
        plantilla=" Hola productor ",
        criterios=criterios_fresas(),
        trace_id="abc",
    )

    assert campana.estado is EstadoCampana.BORRADOR
    assert campana.nombre == "Fresas para Japón"
    assert campana.plantilla == "Hola productor"
    assert campana.avance == 0.0
    assert campana.mensajes_por_segundo() == 0.0
    assert campana.trace_id == "abc"


@pytest.mark.parametrize(
    ("nombre", "plantilla"),
    [("", "hola"), ("campaña", ""), ("  ", "x")],
)
def test_crear_campana_invalida(nombre: str, plantilla: str) -> None:
    with pytest.raises(CampanaInvalida):
        Campana.crear(nombre=nombre, plantilla=plantilla, criterios=criterios_fresas())


def test_flujo_encolar_enviar_y_completar() -> None:
    campana = Campana.crear(
        nombre="Fresas",
        plantilla="aviso",
        criterios=criterios_fresas(),
    )
    inicio = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)

    campana.encolar(3)
    assert campana.estado is EstadoCampana.EN_COLA
    assert campana.total == 3

    campana.iniciar_envio(ahora=inicio)
    assert campana.estado is EstadoCampana.ENVIANDO

    campana.registrar_envio()
    campana.registrar_fallo()
    campana.registrar_envio()

    assert campana.enviados == 2
    assert campana.fallidos == 1
    assert campana.avance == 1.0
    assert campana.estado is EstadoCampana.COMPLETADA
    assert campana.finalizada_en is not None
    assert campana.mensajes_por_segundo(ahora=inicio + timedelta(seconds=3)) == pytest.approx(1.0)


def test_todos_fallidos_marca_campana_fallida() -> None:
    campana = Campana.crear(nombre="x", plantilla="y", criterios=criterios_fresas())
    campana.encolar(2)
    campana.iniciar_envio()
    campana.registrar_fallo()
    campana.registrar_fallo()

    assert campana.estado is EstadoCampana.FALLIDA


def test_throughput_cero_si_no_ha_iniciado() -> None:
    campana = Campana.crear(nombre="x", plantilla="y", criterios=criterios_fresas())
    campana.encolar(10)

    assert campana.mensajes_por_segundo() == 0.0


def test_transicion_invalida_desde_completada() -> None:
    campana = Campana.crear(nombre="x", plantilla="y", criterios=criterios_fresas())
    campana.encolar(1)
    campana.iniciar_envio()
    campana.registrar_envio()

    with pytest.raises(TransicionInvalida):
        campana.marcar_en_espera()


def test_marcar_en_espera_y_reanudar() -> None:
    campana = Campana.crear(nombre="x", plantilla="y", criterios=criterios_fresas())
    campana.encolar(5)
    campana.marcar_en_espera()
    assert campana.estado is EstadoCampana.EN_ESPERA

    campana.reanudar_cola()
    assert campana.estado is EstadoCampana.EN_COLA


def test_no_se_puede_encolar_total_cero() -> None:
    campana = Campana.crear(nombre="x", plantilla="y", criterios=criterios_fresas())
    with pytest.raises(CampanaInvalida):
        campana.encolar(0)


def test_no_registrar_envio_fuera_de_enviando() -> None:
    campana = Campana.crear(nombre="x", plantilla="y", criterios=criterios_fresas())
    campana.encolar(1)
    with pytest.raises(TransicionInvalida):
        campana.registrar_envio()
