"""Aplica las migraciones de Alembic antes de arrancar la API (EVT-09).

    python -m infrastructure.migrar

Con `ATED_REPOSITORIO=memoria` no hace nada. La imagen Docker lo ejecuta antes de uvicorn, y
reintenta mientras la base aún no acepta conexiones (HAProxy arriba, nodos todavía no).
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from pathlib import Path

from alembic import command
from alembic.config import Config as ConfigAlembic
from sqlalchemy.exc import OperationalError

from infrastructure.config import Config

CARPETA_MIGRACIONES = Path(__file__).resolve().parent / "migraciones"
INTENTOS = 10
ESPERA_SEGUNDOS = 3.0

logger = logging.getLogger("eventos.migraciones")


def configuracion_alembic(url: str) -> ConfigAlembic:
    configuracion = ConfigAlembic()
    configuracion.set_main_option("script_location", str(CARPETA_MIGRACIONES))
    # configparser interpreta '%': se duplica para que una contraseña codificada sobreviva.
    configuracion.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return configuracion


def aplicar_migraciones(url: str) -> None:
    command.upgrade(configuracion_alembic(url), "head")


def main(config: Config | None = None, *, espera: Callable[[float], None] = time.sleep) -> int:
    config = config or Config.desde_entorno()
    if config.repositorio != "cockroach":
        logger.info("repositorio=%s: no hay migraciones que aplicar", config.repositorio)
        return 0

    for intento in range(1, INTENTOS + 1):
        try:
            aplicar_migraciones(config.db_url)
        except OperationalError as error:
            logger.warning("la base aún no responde (intento %d/%d): %s", intento, INTENTOS, error)
            if intento < INTENTOS:
                espera(ESPERA_SEGUNDOS)
            continue
        logger.info("migraciones aplicadas")
        return 0

    logger.error("no se pudo migrar la base tras %d intentos", INTENTOS)
    return 1


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    raise SystemExit(main())
