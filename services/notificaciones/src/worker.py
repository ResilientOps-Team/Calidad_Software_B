"""Worker de notificaciones (NOT-04): consume cola, envía correo, ack/retry/DLQ."""

from __future__ import annotations

import logging
import os
import signal
import time
from collections import Counter, OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import partial
from uuid import UUID

from application.casos_uso import COLA_ENVIOS
from domain.campana import Campana, EstadoCampana
from domain.mensaje import MensajeCampana
from domain.puertos import ColaMensajes, EnviadorCorreo, RepositorioCampanas
from infrastructure.config import Config
from infrastructure.fabrica_cola import crear_cola
from infrastructure.fabrica_repositorio import crear_repositorio
from infrastructure.servidor_metricas import ServidorMetricas
from infrastructure.sli import SliEntrega
from infrastructure.smtp_memoria import ErrorEnvio, SmtpEnMemoria

logger = logging.getLogger("notificaciones.worker")

MAX_INTENTOS = 3
CAMPANAS_EN_CACHE = 128
PUERTO_METRICAS = 9094  # el worker no tiene HTTP propio: expone solo /metrics


@dataclass(frozen=True)
class PoliticaVolcado:
    """Cuándo se vuelcan a la base los envíos acumulados.

    Cada escritura cuesta decenas de ms y todos los workers actualizan la misma campaña, así que
    contar mensaje a mensaje limita el rendimiento total sin importar cuántos workers haya.
    """

    lote: int = 50  # se vuelca al acumular tantos envíos...
    intervalo: float = 0.2  # ...o al pasar tantos segundos desde el primero pendiente


def _contar_envios(campana: Campana, cantidad: int) -> None:
    if campana.estado is EstadoCampana.ENVIANDO:
        campana.registrar_resultados(enviados=cantidad)


def _contar_fallo(campana: Campana) -> None:
    if campana.estado is EstadoCampana.ENVIANDO:
        campana.registrar_fallo()


class WorkerNotificaciones:
    def __init__(
        self,
        config: Config | None = None,
        *,
        cola: ColaMensajes | None = None,
        repositorio: RepositorioCampanas | None = None,
        correo: EnviadorCorreo | None = None,
        max_intentos: int = MAX_INTENTOS,
        sli: SliEntrega | None = None,
        reloj: Callable[[], float] = time.time,
        volcado: PoliticaVolcado | None = None,
        campanas_en_cache: int = CAMPANAS_EN_CACHE,
    ) -> None:
        self.config = config or Config.desde_entorno()
        self.cola = cola or crear_cola(self.config)
        self.repositorio = repositorio or crear_repositorio(self.config)
        self.correo = correo or SmtpEnMemoria(latencia=self.config.smtp_latencia_ms / 1000)
        self.max_intentos = max_intentos
        self.sli = sli
        self._reloj = reloj
        self._volcado = volcado or PoliticaVolcado()
        # Enviados cuyo conteo y ack siguen pendientes: se confirman juntos al volcar, así que si
        # el worker cae antes el broker los reentrega y no se pierde ningún conteo.
        self._por_confirmar: list[MensajeCampana] = []
        self._pendiente_desde = 0.0
        # Nombre de las campañas ya iniciadas. El worker solo necesita el nombre (asunto) y saber
        # si debe iniciarla; ninguna cambia mientras se envía, así que se lee una vez por campaña
        # y no una vez por mensaje (cada lectura es un viaje a la base).
        self._nombres: OrderedDict[UUID, str] = OrderedDict()
        self._max_cache = campanas_en_cache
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

    def solicitar_parada(self) -> None:
        """Pide detenerse sin tocar la base: es seguro llamarlo desde un manejador de señal."""
        self._activo = False

    def detener(self) -> None:
        self._activo = False
        self._volcar()
        logger.info("worker detenido")

    def ciclo(self) -> bool:
        """Procesa un mensaje. Devuelve True si había trabajo."""
        if not self._activo:
            raise RuntimeError("el worker no está arrancado")
        mensaje = self.cola.consumir(COLA_ENVIOS)
        if mensaje is None:
            self._volcar()  # sin trabajo: no dejar conteos esperando
            time.sleep(0.01)
            return False
        self._procesar(mensaje)
        if self._toca_volcar():
            self._volcar()
        return True

    def _procesar(self, mensaje: MensajeCampana) -> None:
        nombre = self._nombre_de_campana(mensaje.campana_id)

        try:
            self.correo.enviar(
                destinatario=mensaje.correo,
                asunto=f"Campaña: {nombre}",
                cuerpo=mensaje.cuerpo,
            )
        except ErrorEnvio:
            self._reintentar_o_dlq(mensaje)
            return

        self._registrar_entrega(mensaje, enviado=True)
        if not self._por_confirmar:
            self._pendiente_desde = self._reloj()
        self._por_confirmar.append(mensaje)  # se cuenta y se confirma al volcar

    def _nombre_de_campana(self, campana_id: UUID) -> str:
        """Nombre de la campaña, iniciándola si sigue en cola (solo el primer mensaje escribe)."""
        if campana_id in self._nombres:
            self._nombres.move_to_end(campana_id)
            return self._nombres[campana_id]
        campana = self.repositorio.obtener(campana_id)
        if campana.estado is EstadoCampana.EN_COLA:
            campana = self.repositorio.modificar(campana_id, self._iniciar_si_en_cola)
        self._nombres[campana_id] = campana.nombre
        if len(self._nombres) > self._max_cache:
            self._nombres.popitem(last=False)  # descarta la menos reciente
        return campana.nombre

    @staticmethod
    def _iniciar_si_en_cola(campana: Campana) -> None:
        # Con varios workers, solo el primero en llegar la inicia; los demás la encuentran ya
        # en curso.
        if campana.estado is EstadoCampana.EN_COLA:
            campana.iniciar_envio(ahora=datetime.now(UTC))

    def _toca_volcar(self) -> bool:
        if not self._por_confirmar:
            return False
        if len(self._por_confirmar) >= self._volcado.lote:
            return True
        return self._reloj() - self._pendiente_desde >= self._volcado.intervalo

    def _volcar(self) -> None:
        """Una escritura por campaña con todo lo acumulado y, solo entonces, el ack."""
        if not self._por_confirmar:
            return
        for campana_id, cantidad in Counter(m.campana_id for m in self._por_confirmar).items():
            self.repositorio.modificar(campana_id, partial(_contar_envios, cantidad=cantidad))
        for mensaje in self._por_confirmar:
            self.cola.ack(COLA_ENVIOS, mensaje)
        self._por_confirmar.clear()

    def _registrar_entrega(self, mensaje: MensajeCampana, *, enviado: bool) -> None:
        """SLI de entrega: segundos desde el primer encolado hasta el resultado final."""
        if self.sli is not None:
            self.sli.registrar(self._reloj() - mensaje.encolado_en, enviado=enviado)

    def _reintentar_o_dlq(self, mensaje: MensajeCampana) -> None:
        if mensaje.intentos + 1 >= self.max_intentos:
            self.cola.enviar_a_dlq(COLA_ENVIOS, mensaje)
            self._registrar_entrega(mensaje, enviado=False)
            self.repositorio.modificar(mensaje.campana_id, _contar_fallo)
            logger.warning(
                "mensaje a DLQ campana=%s productor=%s",
                mensaje.campana_id,
                mensaje.productor_id,
            )
            return

        # ColaEnMemoria.reencolar incrementa intentos; Protocol no lo exige.
        if hasattr(self.cola, "reencolar"):
            self.cola.reencolar(COLA_ENVIOS, mensaje)
        else:
            mensaje.intentos += 1
            self.cola.publicar(COLA_ENVIOS, mensaje)
            self.cola.ack(COLA_ENVIOS, mensaje)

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

    def drenar(self, *, limite: int = 10_000) -> int:
        """Procesa hasta vaciar la cola o alcanzar el límite (útil en tests)."""
        self.arrancar()
        procesados = 0
        try:
            while procesados < limite and self.ciclo():
                procesados += 1
        finally:
            self.detener()
        return procesados


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    sli = SliEntrega(Config.desde_entorno().service_name)
    servidor = ServidorMetricas(
        sli, puerto=int(os.getenv("ATED_METRICS_PORT", str(PUERTO_METRICAS)))
    )
    servidor.iniciar()
    worker = WorkerNotificaciones(sli=sli)

    def _senal(_signum: int, _frame: object) -> None:
        worker.solicitar_parada()  # el volcado lo hace el bucle principal al salir

    signal.signal(signal.SIGINT, _senal)
    signal.signal(signal.SIGTERM, _senal)
    try:
        worker.ejecutar()
    finally:
        servidor.detener()


if __name__ == "__main__":
    main()
