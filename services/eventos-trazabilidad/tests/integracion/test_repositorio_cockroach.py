"""EVT-09: el repositorio de eventos sobre un CockroachDB real (Testcontainers)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from domain.enriquecimiento import EnriquecedorEvento
from domain.evento import DatosDerivados, Evento, EventoEntrada
from infrastructure.catalogo_inei import crear_catalogo, crear_geolocalizador
from infrastructure.repositorio_cockroach import RepositorioEventosCockroach

ENRIQUECEDOR = EnriquecedorEvento(crear_catalogo(), crear_geolocalizador())


def _evento(entrada: EventoEntrada, **cambios: object) -> Evento:
    entrada = replace(entrada, **cambios)  # type: ignore[arg-type]
    return Evento(
        entrada=entrada,
        derivados=ENRIQUECEDOR.derivar(entrada),
        trace_id=uuid4().hex,
        nodo="sur",
    )


def test_guardar_y_obtener_conserva_el_evento_y_sus_derivados(
    repo: RepositorioEventosCockroach, entrada_aspirina: EventoEntrada
) -> None:
    evento = _evento(entrada_aspirina)

    repo.guardar(evento)

    assert repo.obtener(evento.id) == evento


def test_conserva_la_zona_horaria_con_la_que_llego_el_evento(
    repo: RepositorioEventosCockroach, entrada_aspirina: EventoEntrada
) -> None:
    evento = _evento(entrada_aspirina)
    repo.guardar(evento)

    recuperado = repo.obtener(evento.id)

    assert recuperado is not None
    assert recuperado.entrada.timestamp.isoformat() == "2026-11-30T09:15:00-05:00"


def test_un_evento_fuera_del_peru_se_guarda_con_derivados_nulos(
    repo: RepositorioEventosCockroach, entrada_aspirina: EventoEntrada
) -> None:
    evento = replace(_evento(entrada_aspirina), derivados=DatosDerivados())

    repo.guardar(evento)

    assert repo.obtener(evento.id) == evento


def test_obtener_un_evento_inexistente_devuelve_none(repo: RepositorioEventosCockroach) -> None:
    assert repo.obtener(uuid4()) is None


def test_listar_devuelve_los_eventos_en_orden_de_registro(
    repo: RepositorioEventosCockroach, entrada_aspirina: EventoEntrada
) -> None:
    inicio = datetime(2026, 12, 6, 12, 0, tzinfo=UTC)
    eventos = [
        replace(_evento(entrada_aspirina), registrado_en=inicio + timedelta(seconds=s))
        for s in (2, 0, 1)
    ]
    for evento in eventos:
        repo.guardar(evento)

    assert repo.listar() == sorted(eventos, key=lambda e: e.registrado_en)


def test_los_eventos_sobreviven_a_un_reinicio_del_servicio(
    repo: RepositorioEventosCockroach, url_migrada: str, entrada_aspirina: EventoEntrada
) -> None:
    evento = _evento(entrada_aspirina)
    repo.guardar(evento)
    repo.cerrar()

    otro = RepositorioEventosCockroach(url_migrada)  # nuevo proceso, nuevas conexiones
    try:
        assert otro.obtener(evento.id) == evento
    finally:
        otro.cerrar()


def test_guardados_concurrentes_no_pierden_eventos(
    repo: RepositorioEventosCockroach, entrada_aspirina: EventoEntrada
) -> None:
    eventos = [_evento(entrada_aspirina, medicamento=f"lote {i}") for i in range(40)]

    with ThreadPoolExecutor(max_workers=8) as hilos:
        list(hilos.map(repo.guardar, eventos))

    assert {e.id for e in repo.listar()} == {e.id for e in eventos}


def test_disponible_si_la_base_responde(repo: RepositorioEventosCockroach) -> None:
    assert repo.disponible() is True


def test_no_disponible_si_la_base_no_responde() -> None:
    repositorio = RepositorioEventosCockroach(
        "cockroachdb+psycopg://eventos@127.0.0.1:1/eventos?sslmode=disable&connect_timeout=1"
    )
    try:
        assert repositorio.disponible() is False
    finally:
        repositorio.cerrar()
