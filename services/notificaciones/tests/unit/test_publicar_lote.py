"""Publicar por lotes: crear una campaña no debe costar un viaje al broker por destinatario."""

from __future__ import annotations

from uuid import uuid4

from application.casos_uso import COLA_ENVIOS, TAMANO_LOTE_PUBLICACION, CrearCampana
from domain.campana import CriteriosSegmentacion
from domain.mensaje import MensajeCampana
from infrastructure.cola_memoria import ColaEnMemoria
from infrastructure.padron_memoria import PadronEnMemoria, ProductorMemoria
from infrastructure.repositorio_memoria import RepositorioCampanasEnMemoria


class ColaQueRegistraLotes(ColaEnMemoria):
    def __init__(self) -> None:
        super().__init__()
        self.tamanos: list[int] = []
        self.publicaciones_sueltas = 0

    def publicar(self, cola, mensaje) -> None:  # type: ignore[no-untyped-def]
        self.publicaciones_sueltas += 1
        super().publicar(cola, mensaje)

    def publicar_lote(self, cola, mensajes) -> None:  # type: ignore[no-untyped-def]
        self.tamanos.append(len(mensajes))
        super().publicar_lote(cola, mensajes)


def _crear(destinatarios: int) -> ColaQueRegistraLotes:
    padron = PadronEnMemoria(
        [ProductorMemoria(str(i), "fresa", "PUNO", f"{i}@x.com") for i in range(destinatarios)]
    )
    cola = ColaQueRegistraLotes()
    CrearCampana(padron, cola, RepositorioCampanasEnMemoria()).ejecutar(
        nombre="Demo",
        plantilla="hola",
        criterios=CriteriosSegmentacion(cultivo="fresa", regiones=("PUNO",)),
        trace_id="t",
    )
    return cola


def test_la_cola_en_memoria_publica_el_lote_en_orden() -> None:
    cola = ColaEnMemoria()
    campana = uuid4()

    cola.publicar_lote(
        COLA_ENVIOS, [MensajeCampana(campana, f"P{i}", f"{i}@x.com", "hola") for i in range(4)]
    )

    assert [cola.consumir(COLA_ENVIOS).productor_id for _ in range(4)] == ["P0", "P1", "P2", "P3"]


def test_crear_una_campana_publica_por_lotes_y_no_de_a_uno() -> None:
    cola = _crear(TAMANO_LOTE_PUBLICACION * 2 + 30)

    assert cola.tamanos == [TAMANO_LOTE_PUBLICACION, TAMANO_LOTE_PUBLICACION, 30]
    assert cola.publicaciones_sueltas == 0


def test_una_campana_pequena_es_un_solo_lote() -> None:
    assert _crear(7).tamanos == [7]


def test_todos_los_destinatarios_llegan_a_la_cola() -> None:
    esperados = TAMANO_LOTE_PUBLICACION + 1

    assert _crear(esperados).profundidad(COLA_ENVIOS) == esperados
