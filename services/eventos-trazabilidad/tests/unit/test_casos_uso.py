from __future__ import annotations

from uuid import uuid4

import pytest

from application.casos_uso import ObtenerEvento, RegistrarEvento
from domain.errores import EventoNoEncontrado
from domain.evento import DatosDerivados, EventoEntrada
from infrastructure.repositorio_memoria import RepositorioEventosEnMemoria


class EnriquecedorFalso:
    def derivar(self, entrada: EventoEntrada) -> DatosDerivados:
        return DatosDerivados(region="PUNO")


def test_registrar_evento_enriquece_y_guarda(entrada_aspirina: EventoEntrada) -> None:
    repo = RepositorioEventosEnMemoria()
    caso = RegistrarEvento(repo, EnriquecedorFalso(), nodo="sur")

    evento = caso.ejecutar(entrada_aspirina, trace_id="abc")

    assert evento.derivados.region == "PUNO"
    assert evento.nodo == "sur"
    assert evento.trace_id == "abc"
    assert repo.obtener(evento.id) == evento


def test_obtener_evento_existente(entrada_aspirina: EventoEntrada) -> None:
    repo = RepositorioEventosEnMemoria()
    evento = RegistrarEvento(repo, EnriquecedorFalso(), nodo="sur").ejecutar(
        entrada_aspirina, trace_id="abc"
    )

    assert ObtenerEvento(repo).ejecutar(evento.id) == evento


def test_obtener_evento_inexistente_lanza_error() -> None:
    with pytest.raises(EventoNoEncontrado):
        ObtenerEvento(RepositorioEventosEnMemoria()).ejecutar(uuid4())
