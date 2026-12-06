"""Con workers en otros procesos, la campaña debe existir antes de que salga el primer mensaje."""

from __future__ import annotations

from application.casos_uso import COLA_ENVIOS, CrearCampana
from domain.campana import CriteriosSegmentacion
from infrastructure.cola_memoria import ColaEnMemoria
from infrastructure.padron_memoria import PadronEnMemoria, ProductorMemoria
from infrastructure.repositorio_memoria import RepositorioCampanasEnMemoria


class ColaEspia(ColaEnMemoria):
    def __init__(self, repositorio: RepositorioCampanasEnMemoria) -> None:
        super().__init__()
        self._repositorio = repositorio
        self.existia_al_publicar: list[bool] = []

    def publicar_lote(self, cola, mensajes) -> None:
        for mensaje in mensajes:
            try:
                self._repositorio.obtener(mensaje.campana_id)
                self.existia_al_publicar.append(True)
            except Exception:  # noqa: BLE001
                self.existia_al_publicar.append(False)
        super().publicar_lote(cola, mensajes)


def test_la_campana_se_guarda_antes_de_publicar_el_primer_mensaje() -> None:
    repo = RepositorioCampanasEnMemoria()
    cola = ColaEspia(repo)
    padron = PadronEnMemoria(
        [ProductorMemoria(str(i), "fresa", "PUNO", f"{i}@x.com") for i in range(3)]
    )

    CrearCampana(padron, cola, repo).ejecutar(
        nombre="Demo",
        plantilla="hola",
        criterios=CriteriosSegmentacion(cultivo="fresa", regiones=("PUNO",)),
        trace_id="t",
    )

    assert cola.profundidad(COLA_ENVIOS) == 3
    assert cola.existia_al_publicar == [True, True, True]
