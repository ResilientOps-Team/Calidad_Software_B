"""`modificar`: cambio atómico de una campaña, para que varios workers no se pisen."""

from __future__ import annotations

import threading
from uuid import uuid4

import pytest

from domain.campana import Campana, CriteriosSegmentacion, EstadoCampana
from domain.errores import CampanaInvalida, CampanaNoEncontrada, TransicionInvalida
from infrastructure.repositorio_memoria import RepositorioCampanasEnMemoria


def _campana(total: int = 200) -> Campana:
    campana = Campana.crear(
        nombre="Demo",
        plantilla="hola",
        criterios=CriteriosSegmentacion(cultivo="fresa", regiones=("PUNO",)),
    )
    campana.encolar(total)
    campana.iniciar_envio()
    return campana


def test_modificar_aplica_el_cambio_y_devuelve_la_campana_actualizada() -> None:
    repo = RepositorioCampanasEnMemoria()
    campana = _campana()
    repo.guardar(campana)

    actualizada = repo.modificar(campana.id, lambda c: c.registrar_envio())

    assert actualizada.enviados == 1
    assert repo.obtener(campana.id).enviados == 1


def test_modificar_una_campana_inexistente_falla() -> None:
    with pytest.raises(CampanaNoEncontrada):
        RepositorioCampanasEnMemoria().modificar(uuid4(), lambda c: None)


def test_si_el_cambio_falla_la_campana_queda_como_estaba() -> None:
    repo = RepositorioCampanasEnMemoria()
    campana = _campana(total=1)
    campana.registrar_envio()  # completada: ya no admite más envíos
    repo.guardar(campana)

    with pytest.raises(TransicionInvalida):
        repo.modificar(campana.id, lambda c: c.registrar_envio())

    assert repo.obtener(campana.id).enviados == 1


def test_el_cambio_que_lanza_a_mitad_no_deja_cambios_parciales() -> None:
    repo = RepositorioCampanasEnMemoria()
    campana = _campana()
    repo.guardar(campana)

    def cambio_roto(c: Campana) -> None:
        c.enviados = 99
        raise CampanaInvalida("falló a mitad")

    with pytest.raises(CampanaInvalida):
        repo.modificar(campana.id, cambio_roto)

    assert repo.obtener(campana.id).enviados == 0


def test_hilos_concurrentes_no_pierden_actualizaciones() -> None:
    repo = RepositorioCampanasEnMemoria()
    campana = _campana(total=200)
    repo.guardar(campana)

    def trabajar() -> None:
        for _ in range(25):
            repo.modificar(campana.id, lambda c: c.registrar_envio())

    hilos = [threading.Thread(target=trabajar) for _ in range(8)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()

    final = repo.obtener(campana.id)
    assert final.enviados == 200
    assert final.estado is EstadoCampana.COMPLETADA
