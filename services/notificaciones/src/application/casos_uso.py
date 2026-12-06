from __future__ import annotations

from uuid import UUID

from domain.campana import Campana, CriteriosSegmentacion
from domain.errores import CampanaInvalida, PadronNoDisponible
from domain.mensaje import MensajeCampana
from domain.planificar import PlanificarCampana
from domain.puertos import ClientePadron, ColaMensajes, Productor, RepositorioCampanas

COLA_ENVIOS = "notificaciones.envio"
TAMANO_PAGINA = 50
TAMANO_LOTE_PUBLICACION = 100  # mensajes por transacción al encolar una campaña


class CrearBorradorCampana:
    """NOT-02: crea la campaña en dominio (estimación vía padrón mockeable)."""

    def __init__(self, planificar: PlanificarCampana) -> None:
        self._planificar = planificar

    def ejecutar(
        self,
        *,
        nombre: str,
        plantilla: str,
        criterios: CriteriosSegmentacion,
        trace_id: str | None = None,
    ) -> Campana:
        return self._planificar.crear_borrador(
            nombre=nombre,
            plantilla=plantilla,
            criterios=criterios,
            trace_id=trace_id,
        )


class CrearCampana:
    """NOT-03: segmenta productores, encola 1 mensaje por destinatario."""

    def __init__(
        self,
        padron: ClientePadron,
        cola: ColaMensajes,
        repositorio: RepositorioCampanas,
        *,
        tamano_pagina: int = TAMANO_PAGINA,
    ) -> None:
        self._padron = padron
        self._cola = cola
        self._repositorio = repositorio
        self._tamano_pagina = tamano_pagina

    def ejecutar(
        self,
        *,
        nombre: str,
        plantilla: str,
        criterios: CriteriosSegmentacion,
        trace_id: str,
    ) -> Campana:
        campana = Campana.crear(
            nombre=nombre,
            plantilla=plantilla,
            criterios=criterios,
            trace_id=trace_id,
        )

        try:
            destinatarios = self._recolectar_productores(criterios)
        except PadronNoDisponible:
            # NOT-07: padrón caído → la campaña queda en espera, no se responde 500.
            campana.marcar_en_espera()
            self._repositorio.guardar(campana)
            return campana
        campana.encolar(len(destinatarios))
        # Primero se guarda: un worker en otro proceso puede recibir el primer mensaje antes de que
        # termine el bucle y necesita encontrar la campaña.
        self._repositorio.guardar(campana)

        mensajes = [
            MensajeCampana(
                campana_id=campana.id,
                productor_id=productor.id,
                correo=productor.correo,
                cuerpo=campana.plantilla,
                trace_id=trace_id,
            )
            for productor in destinatarios
        ]
        for inicio in range(0, len(mensajes), TAMANO_LOTE_PUBLICACION):
            lote = mensajes[inicio : inicio + TAMANO_LOTE_PUBLICACION]
            self._cola.publicar_lote(COLA_ENVIOS, lote)

        return campana

    def _recolectar_productores(self, criterios: CriteriosSegmentacion) -> list[Productor]:
        pagina = 1
        todos: list[Productor] = []
        while True:
            lote = self._padron.listar_productores(
                cultivo=criterios.cultivo,
                regiones=criterios.regiones,
                pagina=pagina,
                tamano=self._tamano_pagina,
            )
            if not lote:
                break
            todos.extend(lote)
            if len(lote) < self._tamano_pagina:
                break
            pagina += 1
        if not todos:
            raise CampanaInvalida("no hay productores para los criterios indicados")
        return todos


class ObtenerCampana:
    """NOT-05: consultar avance y throughput de una campaña."""

    def __init__(self, repositorio: RepositorioCampanas) -> None:
        self._repositorio = repositorio

    def ejecutar(self, campana_id: UUID) -> Campana:
        return self._repositorio.obtener(campana_id)
