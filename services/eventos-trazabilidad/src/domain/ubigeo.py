from __future__ import annotations

from dataclasses import dataclass

from domain.errores import ErrorDominio
from domain.evento import MacroRegion


class UbigeoInvalido(ErrorDominio):
    pass


@dataclass(frozen=True, init=False)
class CodigoUbigeo:
    distrito: str

    def __init__(self, valor: str) -> None:
        valor = valor.strip()
        if len(valor) != 6 or not valor.isdigit():
            raise UbigeoInvalido(f"El ubigeo debe tener 6 dígitos: '{valor}'")
        if not 1 <= int(valor[:2]) <= 25:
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


class UbigeoDesconocido(ErrorDominio):
    pass


_NORTE = {"01", "02", "06", "13", "14", "16", "20", "22", "24"}
_SUR = {"03", "04", "05", "08", "17", "18", "21", "23"}


@dataclass(frozen=True)
class Ubicacion:
    ubigeo: str
    distrito: str
    provincia: str
    region: str
    macro_region: MacroRegion


class CatalogoUbigeo:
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
            distrito = self._distritos[codigo.distrito]
            provincia = self._provincias[codigo.provincia]
            region = self._departamentos[codigo.departamento]
        except KeyError as error:
            raise UbigeoDesconocido(f"Ubigeo no registrado: '{codigo.distrito}'") from error
        if codigo.departamento in _NORTE:
            macro = MacroRegion.NORTE
        elif codigo.departamento in _SUR:
            macro = MacroRegion.SUR
        else:
            macro = MacroRegion.CENTRO
        return Ubicacion(codigo.distrito, distrito, provincia, region, macro)
