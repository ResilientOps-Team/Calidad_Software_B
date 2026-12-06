from __future__ import annotations

from infrastructure.config import Config
from worker import WorkerNotificaciones


def test_worker_arranca_ejecuta_ciclos_y_se_detiene() -> None:
    config = Config(
        service_name="notificaciones",
        version="0.1.0",
        nodo="norte",
        rabbitmq_url="amqp://guest:guest@localhost:5672/",
        smtp_host="mailpit",
        smtp_port=1025,
        padron_url="http://padron-ciudadano:8081",
    )
    worker = WorkerNotificaciones(config)

    worker.ejecutar(max_ciclos=3)

    assert worker.activo is False


def test_ciclo_sin_arrancar_falla() -> None:
    worker = WorkerNotificaciones()

    try:
        worker.ciclo()
        raise AssertionError("debía fallar")
    except RuntimeError as exc:
        assert "no está arrancado" in str(exc)
