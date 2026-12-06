import io
import json
import subprocess
import sys

from conformidad.cli import main

LOG_OK = json.dumps(
    {
        "timestamp": "2026-12-04T21:15:30.123Z",
        "level": "INFO",
        "service": "servicio-prueba",
        "version": "0.1.0",
        "node": "n1",
        "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
        "message": "listo",
    }
)


def test_servicio_conforme_devuelve_0(servicio_conforme, capsys):
    assert main([servicio_conforme]) == 0
    salida = capsys.readouterr().out
    assert "CONFORME" in salida
    assert "[FALLA]" not in salida
    assert "[OMITIDO] logs" in salida


def test_acepta_la_url_con_barra_final(servicio_conforme):
    assert main([servicio_conforme + "/"]) == 0


def test_servicio_no_conforme_devuelve_1_y_dice_que_falla(servicio_no_conforme, capsys):
    assert main([servicio_no_conforme]) == 1
    salida = capsys.readouterr().out
    assert "NO CONFORME" in salida
    for aspecto in ("health", "ready", "metricas", "errores", "traceparent"):
        assert f"[FALLA] {aspecto}" in salida


def test_sin_servicio_devuelve_1(url_sin_servicio, capsys):
    assert main([url_sin_servicio, "--timeout", "1"]) == 1
    assert "no respondió" in capsys.readouterr().out


def test_logs_desde_archivo(servicio_conforme, tmp_path, capsys):
    archivo = tmp_path / "servicio.log"
    archivo.write_text(LOG_OK + "\n", encoding="utf-8")
    assert main([servicio_conforme, "--logs", str(archivo)]) == 0
    assert "[OK] logs" in capsys.readouterr().out


def test_logs_que_no_cumplen_hacen_fallar(servicio_conforme, tmp_path):
    archivo = tmp_path / "servicio.log"
    archivo.write_text("Iniciando servidor...\n", encoding="utf-8")
    assert main([servicio_conforme, "--logs", str(archivo)]) == 1


def test_logs_desde_stdin(servicio_conforme, monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(LOG_OK + "\n"))
    assert main([servicio_conforme, "--logs", "-"]) == 0


def test_se_ejecuta_como_modulo():
    resultado = subprocess.run(
        [sys.executable, "-m", "conformidad", "--help"], capture_output=True, text=True
    )
    assert resultado.returncode == 0
    assert "conformidad" in resultado.stdout


def test_no_falla_en_una_consola_que_no_es_utf8(servicio_conforme, monkeypatch):
    # La consola de Windows usa cp1252, que no tiene "→" ni "·".
    consola = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", consola)
    assert main([servicio_conforme]) == 0
