"""EVT-06: datos temporales derivados del timestamp de un evento."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from domain.calendario import MomentoLocal, es_feriado, semana_epidemiologica
from domain.evento import Turno

LIMA = timezone(timedelta(hours=-5))


class TestHoraLocal:
    def test_convierte_utc_a_hora_de_peru(self) -> None:
        m = MomentoLocal.desde(datetime(2026, 11, 30, 14, 15, tzinfo=UTC))

        assert m.fecha == date(2026, 11, 30)
        assert m.hora == "09:15"

    def test_cambia_de_dia_si_en_peru_aun_es_el_dia_anterior(self) -> None:
        m = MomentoLocal.desde(datetime(2026, 12, 1, 3, 0, tzinfo=UTC))

        assert m.fecha == date(2026, 11, 30)
        assert m.hora == "22:00"


class TestTurno:
    @pytest.mark.parametrize(
        ("hora", "turno"),
        [
            (7, Turno.MANANA),
            (12, Turno.MANANA),
            (13, Turno.TARDE),
            (18, Turno.TARDE),
            (19, Turno.NOCHE),
            (23, Turno.NOCHE),
            (0, Turno.NOCHE),
            (6, Turno.NOCHE),
        ],
    )
    def test_turno_hospitalario_segun_hora_local(self, hora: int, turno: Turno) -> None:
        m = MomentoLocal.desde(datetime(2026, 11, 30, hora, 30, tzinfo=LIMA))

        assert m.turno == turno


class TestDiaSemana:
    @pytest.mark.parametrize(
        ("dia", "nombre", "fin_de_semana"),
        [
            (date(2026, 11, 30), "lunes", False),
            (date(2026, 12, 4), "viernes", False),
            (date(2026, 12, 5), "sábado", True),
            (date(2026, 12, 6), "domingo", True),
        ],
    )
    def test_dia_de_la_semana_en_espanol(self, dia: date, nombre: str, fin_de_semana: bool) -> None:
        m = MomentoLocal.desde(datetime(dia.year, dia.month, dia.day, 10, tzinfo=LIMA))

        assert m.dia_semana == nombre
        assert m.es_fin_de_semana is fin_de_semana


class TestMesYTrimestre:
    @pytest.mark.parametrize(
        ("mes", "trimestre"), [(1, 1), (3, 1), (4, 2), (6, 2), (7, 3), (9, 3), (10, 4), (12, 4)]
    )
    def test_trimestre_segun_mes(self, mes: int, trimestre: int) -> None:
        m = MomentoLocal.desde(datetime(2026, mes, 15, 10, tzinfo=LIMA))

        assert m.mes == mes
        assert m.trimestre == trimestre


class TestFeriados:
    @pytest.mark.parametrize(
        "dia",
        [
            date(2026, 1, 1),  # Año Nuevo
            date(2026, 5, 1),  # Día del Trabajo
            date(2026, 7, 28),  # Fiestas Patrias
            date(2026, 7, 29),
            date(2026, 12, 8),  # Inmaculada Concepción
            date(2026, 12, 25),  # Navidad
            date(2026, 4, 2),  # Jueves Santo 2026 (Pascua: 5 de abril)
            date(2026, 4, 3),  # Viernes Santo 2026
            date(2025, 4, 17),  # Jueves Santo 2025 (Pascua: 20 de abril)
            date(2025, 4, 18),  # Viernes Santo 2025
        ],
    )
    def test_es_feriado_nacional(self, dia: date) -> None:
        assert es_feriado(dia)

    @pytest.mark.parametrize(
        "dia",
        [date(2026, 11, 30), date(2026, 4, 4), date(2026, 4, 5), date(2025, 4, 3)],
    )
    def test_no_es_feriado(self, dia: date) -> None:
        assert not es_feriado(dia)


class TestSemanaEpidemiologica:
    """Semanas de domingo a sábado; la semana 1 es la que contiene el 4 de enero."""

    @pytest.mark.parametrize(
        ("dia", "anio", "semana"),
        [
            (date(2024, 1, 1), 2024, 1),
            (date(2023, 12, 31), 2024, 1),  # domingo que ya pertenece al año siguiente
            (date(2026, 1, 1), 2025, 53),  # jueves que aún pertenece al año anterior
            (date(2026, 1, 3), 2025, 53),
            (date(2026, 1, 4), 2026, 1),
            (date(2026, 11, 30), 2026, 48),
            (date(2021, 1, 2), 2020, 53),
            (date(2026, 12, 31), 2026, 52),
        ],
    )
    def test_semana_y_anio_epidemiologico(self, dia: date, anio: int, semana: int) -> None:
        assert semana_epidemiologica(dia) == (anio, semana)

    def test_momento_local_expone_semana_epidemiologica(self) -> None:
        m = MomentoLocal.desde(datetime(2026, 1, 1, 10, tzinfo=LIMA))

        assert (m.anio_epidemiologico, m.semana_epidemiologica) == (2025, 53)
        assert m.es_feriado
