"""Los tres "ministerios" simulados: cada uno guarda a las personas con un formato distinto."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from generador.errores import Registro, TipoError
from generador.personas import Persona

Formateador = Callable[[str, Registro, Persona], list[str]]


@dataclass(frozen=True)
class Fuente:
    nombre: str
    archivo: str
    delimitador: str
    codificacion: str
    fin_de_linea: str
    cabecera: tuple[str, ...]
    errores: frozenset[TipoError]
    formatear: Formateador
    # Probabilidad de que una persona aparezca por primera vez en esta fuente.
    peso: float

    def id_registro(self, numero: int) -> str:
        return f"{self.nombre}-{numero:07d}"


def _fila_minsa(id_registro: str, r: Registro, p: Persona) -> list[str]:
    return [
        id_registro,
        r.dni,
        r.nombres,
        r.apellido_paterno,
        r.apellido_materno,
        r.fecha_nacimiento.isoformat() if r.fecha_nacimiento else "",
        p.sexo,
        p.ubigeo.codigo,
    ]


def _fila_minagri(id_registro: str, r: Registro, p: Persona) -> list[str]:
    # Paterno y materno en una sola columna: el padrón debe separarlos.
    apellidos = " ".join(a for a in (r.apellido_paterno, r.apellido_materno) if a)
    return [
        id_registro,
        r.dni,
        apellidos.upper(),
        r.nombres.upper(),
        r.fecha_nacimiento.strftime("%d/%m/%Y") if r.fecha_nacimiento else "",
        p.ubigeo.departamento,
        p.ubigeo.provincia,
        p.ubigeo.distrito,
        p.cultivo.upper(),
        f"{p.hectareas:.2f}".replace(".", ","),
        p.celular,
        p.correo,
    ]


def _fila_produce(id_registro: str, r: Registro, p: Persona) -> list[str]:
    return [
        id_registro,
        "DNI",
        r.dni,
        r.apellido_paterno.upper(),
        r.apellido_materno.upper(),
        r.nombres.upper(),
        r.fecha_nacimiento.strftime("%Y%m%d") if r.fecha_nacimiento else "",
        "MASCULINO" if p.sexo == "M" else "FEMENINO",
        str(int(p.ubigeo.codigo)),  # guardado como número: pierde el 0 inicial
        p.actividad,
    ]


_TODOS = frozenset(TipoError)

MINSA = Fuente(
    nombre="MINSA",
    archivo="minsa_pacientes.csv",
    delimitador=",",
    codificacion="utf-8",
    fin_de_linea="\n",
    cabecera=(
        "id_registro", "dni", "nombres", "apellido_paterno", "apellido_materno",
        "fecha_nacimiento", "sexo", "ubigeo_domicilio",
    ),
    errores=_TODOS - {TipoError.DNI_SIN_CERO},
    formatear=_fila_minsa,
    peso=0.45,
)

MINAGRI = Fuente(
    nombre="MINAGRI",
    archivo="minagri_productores.csv",
    delimitador=";",
    codificacion="utf-8-sig",  # con BOM, como lo exporta Excel
    fin_de_linea="\r\n",
    cabecera=(
        "CODIGO", "NRO_DOCUMENTO", "APELLIDOS", "NOMBRES", "FEC_NACIMIENTO", "DEPARTAMENTO",
        "PROVINCIA", "DISTRITO", "CULTIVO", "HECTAREAS", "CELULAR", "CORREO",
    ),
    errores=_TODOS - {TipoError.APELLIDOS_JUNTOS},  # ya vienen juntos por formato
    formatear=_fila_minagri,
    peso=0.35,
)

PRODUCE = Fuente(
    nombre="PRODUCE",
    archivo="produce_administrados.csv",
    delimitador="|",
    codificacion="latin-1",
    fin_de_linea="\n",
    cabecera=(
        "cod_administrado", "tipo_documento", "num_documento", "ape_paterno", "ape_materno",
        "nombres", "fec_nac", "sexo", "cod_ubigeo", "actividad",
    ),
    errores=_TODOS - {TipoError.DNI_SIN_CERO},
    formatear=_fila_produce,
    peso=0.20,
)

FUENTES: tuple[Fuente, ...] = (MINSA, MINAGRI, PRODUCE)
