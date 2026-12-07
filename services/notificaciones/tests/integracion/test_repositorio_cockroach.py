"""Repositorio de campañas contra un CockroachDB real. Se omite si no hay base.

Arranque una con `docker run -p 26257:26257 cockroachdb/cockroach:v24.2.5 start-single-node
--insecure` y cree la base `notificaciones` y su usuario (deploy/database/init), o indique otra con
ATED_DB_TEST_URL.

En Docker Desktop el reloj de la máquina virtual puede desfasarse y CockroachDB responde
"remote wall time is too far ahead" bajo concurrencia. No es un fallo del código: reinicie Docker
Desktop (o la WSL) para resincronizar el reloj. Subir `--max-offset` lo evita, pero encarece
cada escritura.
"""

from __future__ import annotations

import os
import threading
from datetime import UTC, datetime
from uuid import uuid4

import psycopg
import pytest

from domain.campana import Campana, CriteriosSegmentacion, EstadoCampana
from domain.errores import CampanaInvalida, CampanaNoEncontrada
from infrastructure.repositorio_cockroach import RepositorioCampanasCockroach

URL = os.getenv(
    "ATED_DB_TEST_URL", "postgresql://notificaciones@localhost:26257/notificaciones?sslmode=disable"
)


def _hay_base() -> bool:
    try:
        psycopg.connect(URL, connect_timeout=2).close()
    except Exception:  # noqa: BLE001  cualquier fallo de conexión significa "sin base"
        return False
    return True


pytestmark = pytest.mark.skipif(not _hay_base(), reason="no hay CockroachDB en " + URL)


@pytest.fixture
def repo():
    repositorio = RepositorioCampanasCockroach(URL)
    yield repositorio
    repositorio.cerrar()


def _campana(total: int = 200) -> Campana:
    campana = Campana.crear(
        nombre="Fresas",
        plantilla="hola",
        criterios=CriteriosSegmentacion(cultivo="Fresa", regiones=("la libertad", "arequipa")),
        trace_id="t-1",
    )
    campana.encolar(total)
    return campana


def test_guardar_y_obtener_conserva_todos_los_campos(repo: RepositorioCampanasCockroach) -> None:
    campana = _campana()
    campana.iniciar_envio(ahora=datetime(2026, 12, 6, 12, 0, tzinfo=UTC))
    campana.registrar_envio()

    repo.guardar(campana)

    assert repo.obtener(campana.id) == campana


def test_guardar_dos_veces_actualiza_en_lugar_de_duplicar(
    repo: RepositorioCampanasCockroach,
) -> None:
    campana = _campana()
    repo.guardar(campana)
    campana.iniciar_envio()
    repo.guardar(campana)

    assert repo.obtener(campana.id).estado is EstadoCampana.ENVIANDO


def test_obtener_una_campana_inexistente_falla(repo: RepositorioCampanasCockroach) -> None:
    with pytest.raises(CampanaNoEncontrada):
        repo.obtener(uuid4())


def test_modificar_aplica_el_cambio_y_lo_persiste(repo: RepositorioCampanasCockroach) -> None:
    campana = _campana()
    campana.iniciar_envio()
    repo.guardar(campana)

    actualizada = repo.modificar(campana.id, lambda c: c.registrar_envio())

    assert actualizada.enviados == 1
    assert repo.obtener(campana.id).enviados == 1


def test_modificar_una_campana_inexistente_falla(repo: RepositorioCampanasCockroach) -> None:
    with pytest.raises(CampanaNoEncontrada):
        repo.modificar(uuid4(), lambda c: None)


def test_si_el_cambio_falla_no_se_guarda_nada(repo: RepositorioCampanasCockroach) -> None:
    campana = _campana()
    campana.iniciar_envio()
    repo.guardar(campana)

    def cambio_roto(c: Campana) -> None:
        c.enviados = 99
        raise CampanaInvalida("falló a mitad")

    with pytest.raises(CampanaInvalida):
        repo.modificar(campana.id, cambio_roto)

    assert repo.obtener(campana.id).enviados == 0


def test_hilos_concurrentes_no_pierden_actualizaciones(repo: RepositorioCampanasCockroach) -> None:
    campana = _campana(total=200)
    campana.iniciar_envio()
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


def test_dos_instancias_comparten_el_estado_como_dos_procesos() -> None:
    api, worker = RepositorioCampanasCockroach(URL), RepositorioCampanasCockroach(URL)
    try:
        campana = _campana()
        campana.iniciar_envio()
        api.guardar(campana)

        worker.modificar(campana.id, lambda c: c.registrar_envio())

        assert api.obtener(campana.id).enviados == 1
    finally:
        api.cerrar()
        worker.cerrar()


def test_varias_instancias_arrancando_a_la_vez_crean_el_esquema_sin_error() -> None:
    errores: list[Exception] = []

    def arrancar() -> None:
        repositorio = RepositorioCampanasCockroach(URL)
        try:
            repositorio.obtener(uuid4())
        except CampanaNoEncontrada:
            pass  # lo esperado: el esquema existe y la campaña no
        except Exception as exc:  # noqa: BLE001
            errores.append(exc)
        finally:
            repositorio.cerrar()

    hilos = [threading.Thread(target=arrancar) for _ in range(6)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()

    assert errores == []
