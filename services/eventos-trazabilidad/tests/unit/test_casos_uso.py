from __future__ import annotations

import logging
from uuid import uuid4

import pytest

from application.casos_uso import ObtenerEvento, RegistrarEvento
from domain.errores import EventoNoEncontrado, PublicacionFallida
from domain.evento import DatosDerivados, Evento, EventoEntrada
from infrastructure.publicador_memoria import PublicadorEventosEnMemoria
from infrastructure.repositorio_memoria import RepositorioEventosEnMemoria


class EnriquecedorFalso:
    def derivar(self, entrada: EventoEntrada) -> DatosDerivados:
        return DatosDerivados(region="PUNO")


class PublicadorCaido:
    def publicar(self, evento: Evento) -> None:
        raise PublicacionFallida("el broker no confirmó")

    def disponible(self) -> bool:
        return False


class PublicadorQueMiraElRepositorio:
    """Registra si el evento ya estaba guardado cuando se publicó."""

    def __init__(self, repo: RepositorioEventosEnMemoria) -> None:
        self.repo = repo
        self.guardado_al_publicar: bool | None = None

    def publicar(self, evento: Evento) -> None:
        self.guardado_al_publicar = self.repo.obtener(evento.id) is not None

    def disponible(self) -> bool:
        return True


def _registrar(
    repo: RepositorioEventosEnMemoria, publicador: object | None = None
) -> RegistrarEvento:
    return RegistrarEvento(
        repo,
        EnriquecedorFalso(),
        nodo="sur",
        publicador=publicador or PublicadorEventosEnMemoria(),
    )


def test_registrar_evento_enriquece_y_guarda(entrada_aspirina: EventoEntrada) -> None:
    repo = RepositorioEventosEnMemoria()
    caso = _registrar(repo)

    evento = caso.ejecutar(entrada_aspirina, trace_id="abc")

    assert evento.derivados.region == "PUNO"
    assert evento.nodo == "sur"
    assert evento.trace_id == "abc"
    assert repo.obtener(evento.id) == evento


def test_obtener_evento_existente(entrada_aspirina: EventoEntrada) -> None:
    repo = RepositorioEventosEnMemoria()
    evento = _registrar(repo).ejecutar(entrada_aspirina, trace_id="abc")

    assert ObtenerEvento(repo).ejecutar(evento.id) == evento


def test_registrar_evento_publica_evento_registrado(entrada_aspirina: EventoEntrada) -> None:
    publicador = PublicadorEventosEnMemoria()

    evento = _registrar(RepositorioEventosEnMemoria(), publicador).ejecutar(
        entrada_aspirina, trace_id="abc"
    )

    assert publicador.publicados == [evento]


def test_publica_solo_despues_de_guardar(entrada_aspirina: EventoEntrada) -> None:
    repo = RepositorioEventosEnMemoria()
    publicador = PublicadorQueMiraElRepositorio(repo)

    _registrar(repo, publicador).ejecutar(entrada_aspirina, trace_id="abc")

    assert publicador.guardado_al_publicar is True


def test_si_el_broker_falla_el_evento_queda_registrado_y_se_informa(
    entrada_aspirina: EventoEntrada, caplog: pytest.LogCaptureFixture
) -> None:
    repo = RepositorioEventosEnMemoria()

    with caplog.at_level(logging.ERROR, logger="eventos.publicacion"):
        evento = _registrar(repo, PublicadorCaido()).ejecutar(entrada_aspirina, trace_id="abc")

    assert repo.obtener(evento.id) == evento
    assert str(evento.id) in caplog.text
    assert "trace_id=abc" in caplog.text


def test_obtener_evento_inexistente_lanza_error() -> None:
    with pytest.raises(EventoNoEncontrado):
        ObtenerEvento(RepositorioEventosEnMemoria()).ejecutar(uuid4())
