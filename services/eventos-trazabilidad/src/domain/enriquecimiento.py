# TODO(EVT-04/EVT-06): derivaciones con TDD.
from __future__ import annotations

from domain.evento import DatosDerivados, EventoEntrada


class EnriquecedorBase:
    def derivar(self, entrada: EventoEntrada) -> DatosDerivados:
        return DatosDerivados()
