from __future__ import annotations

from dataclasses import dataclass

from domain.campana import CriteriosSegmentacion
from domain.puertos import Productor


@dataclass(frozen=True)
class ProductorFake:
    id: str
    cultivo: str
    region: str
    correo: str


class PadronFake:
    """Padrón en memoria para las pruebas de NOT-02."""

    def __init__(self, productores: list[ProductorFake]) -> None:
        self.productores = productores
        self.consultas = 0

    def listar_productores(
        self,
        *,
        cultivo: str,
        regiones: tuple[str, ...] | None,
        pagina: int,
        tamano: int,
    ) -> list[Productor]:
        self.consultas += 1
        filtrados = [
            p
            for p in self.productores
            if p.cultivo.casefold() == cultivo.casefold()
            and (regiones is None or p.region.upper() in {r.upper() for r in regiones})
        ]
        inicio = (pagina - 1) * tamano
        return list(filtrados[inicio : inicio + tamano])

    def contar_productores(self, criterios: CriteriosSegmentacion) -> int:
        self.consultas += 1
        return len(
            [
                p
                for p in self.productores
                if p.cultivo.casefold() == criterios.cultivo
                and p.region.upper() in criterios.regiones
            ]
        )
