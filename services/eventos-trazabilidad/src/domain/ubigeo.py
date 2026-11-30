"""Ubigeo del INEI: código de 6 dígitos DDPPdd (departamento, provincia, distrito)."""

from __future__ import annotations

from dataclasses import dataclass

from domain.errores import ErrorDominio
from domain.evento import MacroRegion


class UbigeoInvalido(ErrorDominio):
    """El código no tiene el formato de un ubigeo."""


class UbigeoDesconocido(ErrorDominio):
    """El código tiene formato válido pero no está en el catálogo."""


# Macro-región de cada departamento, alineada a los nodos norte/centro/sur de la BD.
_MACRO_POR_DEPARTAMENTO: dict[str, MacroRegion] = {
    # Amazonas, Áncash, Cajamarca, La Libertad, Lambayeque, Loreto, Piura, San Martín, Tumbes
    **dict.fromkeys(["01", "02", "06", "13", "14", "16", "20", "22", "24"], MacroRegion.NORTE),
    # Callao, Huancavelica, Huánuco, Ica, Junín, Lima, Pasco, Ucayali
    **dict.fromkeys(["07", "09", "10", "11", "12", "15", "19", "25"], MacroRegion.CENTRO),
    # Apurímac, Arequipa, Ayacucho, Cusco, Madre de Dios, Moquegua, Puno, Tacna
    **dict.fromkeys(["03", "04", "05", "08", "17", "18", "21", "23"], MacroRegion.SUR),
}


@dataclass(frozen=True, init=False)
class CodigoUbigeo:
    distrito: str

    def __init__(self, valor: str) -> None:
        valor = valor.strip()
        if len(valor) != 6 or not valor.isdigit():
            raise UbigeoInvalido(f"El ubigeo debe tener 6 dígitos: '{valor}'")
        if valor[:2] not in _MACRO_POR_DEPARTAMENTO:
            raise UbigeoInvalido(f"Departamento inexistente en el ubigeo '{valor}'")
        if valor[2:4] == "00" or valor[4:6] == "00":
            raise UbigeoInvalido(f"Provincia o distrito en 00 en el ubigeo '{valor}'")
        object.__setattr__(self, "distrito", valor)

    @property
    def departamento(self) -> str:
        return self.distrito[:2]

    @property
    def provincia(self) -> str:
        return self.distrito[:4]

    @property
    def macro_region(self) -> MacroRegion:
        return _MACRO_POR_DEPARTAMENTO[self.departamento]


@dataclass(frozen=True)
class Ubicacion:
    ubigeo: str
    distrito: str
    provincia: str
    region: str
    macro_region: MacroRegion


class CatalogoUbigeo:
    """Nombres por código. Las claves son códigos de departamento, provincia y distrito."""

    def __init__(
        self,
        departamentos: dict[str, str],
        provincias: dict[str, str],
        distritos: dict[str, str],
    ) -> None:
        self._departamentos = departamentos
        self._provincias = provincias
        self._distritos = distritos

    def resolver(self, valor: str) -> Ubicacion:
        codigo = CodigoUbigeo(valor)
        try:
            return Ubicacion(
                ubigeo=codigo.distrito,
                distrito=self._distritos[codigo.distrito],
                provincia=self._provincias[codigo.provincia],
                region=self._departamentos[codigo.departamento],
                macro_region=codigo.macro_region,
            )
        except KeyError as error:
            raise UbigeoDesconocido(f"Ubigeo no registrado: '{codigo.distrito}'") from error
