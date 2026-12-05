from __future__ import annotations

from dataclasses import dataclass

from domain.campana import CriteriosSegmentacion


@dataclass(frozen=True)
class ProductorMemoria:
    id: str
    cultivo: str
    region: str
    correo: str


def productores_demo() -> list[ProductorMemoria]:
    """Semilla para laboratorio (sustituible por el padrón real)."""
    base: list[ProductorMemoria] = []
    for i in range(1, 101):
        region = "LA LIBERTAD" if i % 2 else "AREQUIPA"
        base.append(
            ProductorMemoria(
                id=f"P-{i:04d}",
                cultivo="fresa",
                region=region,
                correo=f"productor{i}@ejemplo.pe",
            )
        )
    for i in range(1, 21):
        base.append(
            ProductorMemoria(
                id=f"C-{i:04d}",
                cultivo="cafe",
                region="CUSCO",
                correo=f"cafe{i}@ejemplo.pe",
            )
        )
    return base


class PadronEnMemoria:
    def __init__(self, productores: list[ProductorMemoria] | None = None) -> None:
        self._productores = productores or productores_demo()

    def listar_productores(
        self,
        *,
        cultivo: str,
        regiones: tuple[str, ...] | None,
        pagina: int,
        tamano: int,
    ) -> list[ProductorMemoria]:
        filtrados = [
            p
            for p in self._productores
            if p.cultivo.casefold() == cultivo.casefold()
            and (regiones is None or p.region.upper() in {r.upper() for r in regiones})
        ]
        inicio = max(pagina - 1, 0) * tamano
        return filtrados[inicio : inicio + tamano]

    def contar_productores(self, criterios: CriteriosSegmentacion) -> int:
        return len(
            [
                p
                for p in self._productores
                if p.cultivo.casefold() == criterios.cultivo
                and p.region.upper() in criterios.regiones
            ]
        )
