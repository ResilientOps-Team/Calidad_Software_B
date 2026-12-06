"""EVT-09: `python -m infrastructure.migrar` aplica las migraciones de Alembic al arrancar."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy.exc import OperationalError

from infrastructure import migrar
from infrastructure.config import Config

URL = "cockroachdb+psycopg://eventos@db:26257/eventos?sslmode=disable"


def _config(repositorio: str) -> Config:
    return Config(
        service_name="eventos-trazabilidad",
        version="0.1.0",
        nodo="centro",
        repositorio=repositorio,
        db_url=URL,
    )


def test_con_repositorio_en_memoria_no_hay_nada_que_migrar(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    aplicadas: list[str] = []
    monkeypatch.setattr(migrar, "aplicar_migraciones", aplicadas.append)

    assert migrar.main(_config("memoria")) == 0
    assert aplicadas == []


def test_con_cockroach_migra_la_base_configurada(monkeypatch: pytest.MonkeyPatch) -> None:
    aplicadas: list[str] = []
    monkeypatch.setattr(migrar, "aplicar_migraciones", aplicadas.append)

    assert migrar.main(_config("cockroach")) == 0
    assert aplicadas == [URL]


def test_reintenta_mientras_la_base_aun_no_responde(monkeypatch: pytest.MonkeyPatch) -> None:
    intentos: list[str] = []

    def aplicar(url: str) -> None:
        intentos.append(url)
        if len(intentos) < 3:
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    monkeypatch.setattr(migrar, "aplicar_migraciones", aplicar)

    assert migrar.main(_config("cockroach"), espera=lambda _: None) == 0
    assert len(intentos) == 3


def test_se_rinde_si_la_base_nunca_responde(monkeypatch: pytest.MonkeyPatch) -> None:
    def aplicar(url: str) -> None:
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    monkeypatch.setattr(migrar, "aplicar_migraciones", aplicar)

    assert migrar.main(_config("cockroach"), espera=lambda _: None) == 1


def test_la_configuracion_de_alembic_apunta_a_las_migraciones_del_paquete() -> None:
    config = migrar.configuracion_alembic("cockroachdb+psycopg://u:p%40ss@db/eventos")

    carpeta = Path(config.get_main_option("script_location") or "")
    assert (carpeta / "env.py").is_file()
    assert any((carpeta / "versions").glob("0001_*.py"))
    # configparser interpreta '%': la contraseña codificada en la URL no debe romperla.
    assert config.get_main_option("sqlalchemy.url") == "cockroachdb+psycopg://u:p%40ss@db/eventos"
