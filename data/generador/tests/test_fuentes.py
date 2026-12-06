from __future__ import annotations

from datetime import date

from generador.catalogos import Ubigeo
from generador.errores import Registro, TipoError
from generador.fuentes import FUENTES, MINAGRI, MINSA, PRODUCE
from generador.personas import Persona

PERSONA = Persona(
    id="P-0000001",
    dni="01234567",
    nombres="José Luis",
    apellido_paterno="Núñez",
    apellido_materno="Quispe",
    fecha_nacimiento=date(1985, 3, 14),
    sexo="M",
    ubigeo=Ubigeo("010101", "AMAZONAS", "CHACHAPOYAS", "CHACHAPOYAS"),
    celular="987654321",
    correo="jose.nunez.1@ated.test",
    cultivo="Fresa",
    hectareas=2.5,
    actividad="PESCA ARTESANAL",
)


def test_minsa_columnas_separadas_y_fecha_iso() -> None:
    fila = MINSA.formatear("MINSA-0000001", Registro.desde(PERSONA), PERSONA)

    assert fila == [
        "MINSA-0000001", "01234567", "José Luis", "Núñez", "Quispe", "1985-03-14", "M", "010101",
    ]


def test_minagri_apellidos_juntos_en_mayusculas_y_decimales_con_coma() -> None:
    fila = MINAGRI.formatear("MINAGRI-0000001", Registro.desde(PERSONA), PERSONA)

    assert fila == [
        "MINAGRI-0000001", "01234567", "NÚÑEZ QUISPE", "JOSÉ LUIS", "14/03/1985", "AMAZONAS",
        "CHACHAPOYAS", "CHACHAPOYAS", "FRESA", "2,50", "987654321", "jose.nunez.1@ated.test",
    ]


def test_minagri_sin_materno_deja_solo_el_paterno() -> None:
    r = Registro.desde(PERSONA)
    r.apellido_materno = ""

    assert MINAGRI.formatear("MINAGRI-0000001", r, PERSONA)[2] == "NÚÑEZ"


def test_produce_fecha_compacta_y_ubigeo_sin_cero_inicial() -> None:
    fila = PRODUCE.formatear("PRODUCE-0000001", Registro.desde(PERSONA), PERSONA)

    assert fila == [
        "PRODUCE-0000001", "DNI", "01234567", "NÚÑEZ", "QUISPE", "JOSÉ LUIS", "19850314",
        "MASCULINO", "10101", "PESCA ARTESANAL",
    ]


def test_campos_vacios_si_falta_la_fecha() -> None:
    r = Registro.desde(PERSONA)
    r.fecha_nacimiento = None

    assert MINSA.formatear("x", r, PERSONA)[5] == ""
    assert MINAGRI.formatear("x", r, PERSONA)[4] == ""
    assert PRODUCE.formatear("x", r, PERSONA)[6] == ""


def test_las_tres_fuentes_tienen_formatos_distintos() -> None:
    assert len({f.delimitador for f in FUENTES}) == 3
    assert len({f.codificacion for f in FUENTES}) == 3
    assert len({f.cabecera for f in FUENTES}) == 3


def test_cada_fila_tiene_tantas_columnas_como_la_cabecera() -> None:
    for fuente in FUENTES:
        fila = fuente.formatear(fuente.id_registro(1), Registro.desde(PERSONA), PERSONA)
        assert len(fila) == len(fuente.cabecera)


def test_errores_que_no_aplican_por_formato() -> None:
    assert TipoError.APELLIDOS_JUNTOS not in MINAGRI.errores  # ya vienen juntos
    assert TipoError.DNI_SIN_CERO in MINAGRI.errores  # exportado desde Excel
    assert TipoError.DNI_SIN_CERO not in MINSA.errores


def test_pesos_suman_uno() -> None:
    assert abs(sum(f.peso for f in FUENTES) - 1) < 1e-9


def test_id_registro_con_prefijo_de_la_fuente() -> None:
    assert MINSA.id_registro(123) == "MINSA-0000123"
    assert PRODUCE.id_registro(77) == "PRODUCE-0000077"
