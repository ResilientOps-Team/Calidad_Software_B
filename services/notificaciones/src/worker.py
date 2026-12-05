"""Worker de notificaciones (esqueleto NOT-01; consumo real en NOT-04)."""

from __future__ import annotations

import logging
import signal
import time

from infrastructure.config import Config

logger = logging.getLogger("notificaciones.worker")


class WorkerNotificaciones:
    """Proceso que consumirá la cola RabbitMQ y enviará por SMTP a Mailpit."""

    def __init__(self, config: Config | None = None) -> None:
        self.config = config or Config.desde_entorno()
        self._activo = False

    @property
    def activo(self) -> bool:
        return self._activo

    def arrancar(self) -> None:
        self._activo = True
        logger.info(
            "worker listo service=%s version=%s nodo=%s cola=%s smtp=%s:%s",
            self.config.service_name,
            self.config.version,
            self.config.nodo,
            self.config.rabbitmq_url,
            self.config.smtp_host,
            self.config.smtp_port,
        )

    def detener(self) -> None:
        self._activo = False
        logger.info("worker detenido")

    def ciclo(self) -> None:
        """Un tick del bucle. NOT-04 reemplazará esto por consume + ack/retry."""
        if not self._activo:
            raise RuntimeError("el worker no está arrancado")
        time.sleep(0.01)

    def ejecutar(self, *, max_ciclos: int | None = None) -> None:
        self.arrancar()
        ciclos = 0
        try:
            while self._activo:
                self.ciclo()
                ciclos += 1
                if max_ciclos is not None and ciclos >= max_ciclos:
                    break
        finally:
            self.detener()


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    worker = WorkerNotificaciones()

    def _senal(_signum: int, _frame: object) -> None:
        worker.detener()

    signal.signal(signal.SIGINT, _senal)
    signal.signal(signal.SIGTERM, _senal)
    worker.ejecutar()


if __name__ == "__main__":
    main()
