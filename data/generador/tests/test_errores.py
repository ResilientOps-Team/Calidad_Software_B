from __future__ import annotations

import random
from datetime import date

import pytest

from generador.errores import PROBABILIDADES, Registro, TipoError, aplicar_errores, introducir_typo
from generador.personas import sin_tildes


def registro(**cambios: object) -> Registro:
    base: dict[str, object] = {
        "dni": "01234567",
        "nombres": "José Luis",
        "apellido_paterno": "Núñez",
        "apellido_materno": "Quispe",
        "fecha_nacimiento": date(1985, 3, 14),
    }
    base.update(cambios)
    return Registro(**base)  # type: ignore[arg-type]


class _SiempreSi(random.Random):
    """rng que hace que todo error con probabilidad > 0 se aplique."""

    def random(self) -> float:
        return 0.0


def aplicar_solo(tipo: TipoError, r: Registro, semilla: int = 1) -> list[TipoError]:
    rng = _SiempreSi(semilla)
    return aplicar_errores(r, [tipo], rng)


class TestSinTildes:
    @pytest.mark.parametrize(
        ("entrada", "salida"),
        [("Núñez", "Nunez"), ("Güere", "Guere"), ("Ñahui", "Nahui"), ("ÁNGEL", "ANGEL"),
         ("Quispe", "Quispe")],
    )
    def test_quita_tildes_dieresis_y_enie(self, entrada: str, salida: str) -> None:
        assert sin_tildes(entrada) == salida

    def test_se_anota_solo_si_cambio_algo(self) -> None:
        sin_cambio = registro(nombres="Ana", apellido_paterno="Rojas", apellido_materno="Paz")

        assert aplicar_solo(TipoError.SIN_TILDES, sin_cambio) == []

    def test_quita_tildes_de_nombres_y_apellidos(self) -> None:
        r = registro()

        assert aplicar_solo(TipoError.SIN_TILDES, r) == [TipoError.SIN_TILDES]
        assert (r.nombres, r.apellido_paterno) == ("Jose Luis", "Nunez")


class TestTypo:
    @pytest.mark.parametrize("semilla", range(30))
    def test_cambia_el_texto_y_no_lo_deja_vacio(self, semilla: int) -> None:
        resultado = introducir_typo("Flores", random.Random(semilla))

        assert resultado != "Flores"
        assert resultado.strip()

    def test_sustitucion_fonetica_respeta_mayusculas(self) -> None:
        vistos = {introducir_typo("Yupanqui", random.Random(s)) for s in range(200)}

        assert "Llupanqui" in vistos
        assert "LLupanqui" not in vistos

    def test_texto_de_una_letra_cambia_a_otra_forma(self) -> None:
        assert introducir_typo("A", random.Random(0)) == "AA"

    def test_texto_sin_letras_queda_igual(self) -> None:
        assert introducir_typo("--", random.Random(0)) == "--"


class TestApellidos:
    def test_apellidos_juntos_en_el_paterno(self) -> None:
        r = registro()

        assert aplicar_solo(TipoError.APELLIDOS_JUNTOS, r) == [TipoError.APELLIDOS_JUNTOS]
        assert (r.apellido_paterno, r.apellido_materno) == ("Núñez Quispe", "")

    def test_sin_materno_no_se_pueden_juntar(self) -> None:
        assert aplicar_solo(TipoError.APELLIDOS_JUNTOS, registro(apellido_materno="")) == []

    def test_sin_apellido_materno(self) -> None:
        r = registro()

        assert aplicar_solo(TipoError.SIN_APELLIDO_MATERNO, r) == [TipoError.SIN_APELLIDO_MATERNO]
        assert r.apellido_materno == ""
        assert aplicar_solo(TipoError.SIN_APELLIDO_MATERNO, r) == []


class TestNombres:
    def test_segundo_nombre_omitido(self) -> None:
        r = registro()

        assert aplicar_solo(TipoError.SEGUNDO_NOMBRE_OMITIDO, r) == [
            TipoError.SEGUNDO_NOMBRE_OMITIDO
        ]
        assert r.nombres == "José"

    def test_con_un_solo_nombre_no_aplica(self) -> None:
        assert aplicar_solo(TipoError.SEGUNDO_NOMBRE_OMITIDO, registro(nombres="Rosa")) == []

    @pytest.mark.parametrize("semilla", range(20))
    def test_espacios_extra_no_cambian_las_letras(self, semilla: int) -> None:
        r = registro()

        assert aplicar_solo(TipoError.ESPACIOS_EXTRA, r, semilla) == [TipoError.ESPACIOS_EXTRA]
        campos = (r.nombres, r.apellido_paterno, r.apellido_materno)
        assert campos != ("José Luis", "Núñez", "Quispe")
        assert tuple(" ".join(c.split()) for c in campos) == ("José Luis", "Núñez", "Quispe")


class TestDniYFecha:
    def test_dni_faltante(self) -> None:
        r = registro()

        assert aplicar_solo(TipoError.DNI_FALTANTE, r) == [TipoError.DNI_FALTANTE]
        assert r.dni == ""
        assert aplicar_solo(TipoError.DNI_FALTANTE, r) == []

    def test_dni_sin_cero_pierde_los_ceros_iniciales(self) -> None:
        r = registro(dni="00123456")

        assert aplicar_solo(TipoError.DNI_SIN_CERO, r) == [TipoError.DNI_SIN_CERO]
        assert r.dni == "123456"

    def test_dni_sin_cero_inicial_no_cambia(self) -> None:
        assert aplicar_solo(TipoError.DNI_SIN_CERO, registro(dni="71234567")) == []

    def test_fecha_faltante(self) -> None:
        r = registro()

        assert aplicar_solo(TipoError.FECHA_FALTANTE, r) == [TipoError.FECHA_FALTANTE]
        assert r.fecha_nacimiento is None
        assert aplicar_solo(TipoError.FECHA_FALTANTE, r) == []


class TestAplicarErrores:
    def test_solo_aplica_los_errores_permitidos_para_la_fuente(self) -> None:
        r = registro()

        aplicados = aplicar_errores(r, [TipoError.DNI_FALTANTE], _SiempreSi(0))

        assert aplicados == [TipoError.DNI_FALTANTE]
        assert r.apellido_materno == "Quispe"

    def test_ningun_error_si_el_azar_no_lo_elige(self) -> None:
        class _NuncaSi(random.Random):
            def random(self) -> float:
                return 1.0

        r = registro()

        assert aplicar_errores(r, list(TipoError), _NuncaSi(0)) == []
        assert r == registro()

    def test_todo_tipo_de_error_tiene_probabilidad(self) -> None:
        assert set(PROBABILIDADES) == set(TipoError)
        assert all(0 < p <= 1 for p in PROBABILIDADES.values())
