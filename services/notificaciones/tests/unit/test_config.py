from __future__ import annotations

import os

from infrastructure.config import Config


def test_config_por_defecto(monkeypatch) -> None:
    for clave in list(os.environ):
        if clave.startswith("ATED_"):
            monkeypatch.delenv(clave, raising=False)

    config = Config.desde_entorno()

    assert config.service_name == "notificaciones"
    assert config.version == "0.1.0"
    assert config.nodo == "centro"
    assert config.smtp_port == 1025


def test_config_desde_variables(monkeypatch) -> None:
    monkeypatch.setenv("ATED_SERVICE_NAME", "notificaciones-test")
    monkeypatch.setenv("ATED_NODO", "norte")
    monkeypatch.setenv("ATED_SMTP_PORT", "1026")

    config = Config.desde_entorno()

    assert config.service_name == "notificaciones-test"
    assert config.nodo == "norte"
    assert config.smtp_port == 1026
