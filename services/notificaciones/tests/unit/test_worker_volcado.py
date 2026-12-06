"""El worker vuelca los conteos por lotes: cada escritura a la base cuesta decenas de ms."""

from __future__ import annotations

from application.casos_uso import COLA_ENVIOS, CrearCampana
from domain.campana import CriteriosSegmentacion, EstadoCampana
from infrastructure.cola_memoria import ColaEnMemoria
from infrastructure.config import Config
from infrastructure.padron_memoria import PadronEnMemoria, ProductorMemoria
from infrastructure.repositorio_memoria import RepositorioCampanasEnMemoria
from infrastructure.smtp_memoria import SmtpEnMemoria
from worker import PoliticaVolcado, WorkerNotificaciones


def _config() -> Config:
    return Config(
        service_name="notificaciones",
        version="0.1.0",
        nodo="norte",
        rabbitmq_url="amqp://guest:guest@localhost:5672/",
        smtp_host="mailpit",
        smtp_port=1025,
        padron_url="http://padron:8081",
    )


class RepositorioContador(RepositorioCampanasEnMemoria):
    def __init__(self) -> None:
        super().__init__()
        self.modificaciones = 0

    def modificar(self, campana_id, cambio):  # type: ignore[no-untyped-def]
        self.modificaciones += 1
        return super().modificar(campana_id, cambio)


class Reloj:
    def __init__(self) -> None:
        self.ahora = 1000.0

    def __call__(self) -> float:
        return self.ahora


def _preparar(destinatarios: int, *, smtp: SmtpEnMemoria | None = None):
    padron = PadronEnMemoria(
        [ProductorMemoria(str(i), "fresa", "PUNO", f"{i}@x.com") for i in range(destinatarios)]
    )
    cola, repo = ColaEnMemoria(), RepositorioContador()
    campana = CrearCampana(padron, cola, repo).ejecutar(
        nombre="Demo",
        plantilla="hola",
        criterios=CriteriosSegmentacion(cultivo="fresa", regiones=("PUNO",)),
        trace_id="t",
    )
    return campana, cola, repo, smtp or SmtpEnMemoria()


def _worker(cola, repo, smtp, *, lote: int = 50, intervalo: float = 0.2, reloj=None):
    return WorkerNotificaciones(
        _config(),
        cola=cola,
        repositorio=repo,
        correo=smtp,
        volcado=PoliticaVolcado(lote=lote, intervalo=intervalo),
        **({"reloj": reloj} if reloj else {}),
    )


def test_cien_envios_se_vuelcan_en_dos_escrituras_mas_el_inicio() -> None:
    campana, cola, repo, smtp = _preparar(100)

    _worker(cola, repo, smtp, lote=50).drenar()

    assert repo.modificaciones == 1 + 2  # iniciar la campaña + 2 lotes de 50
    final = repo.obtener(campana.id)
    assert (final.enviados, final.estado) == (100, EstadoCampana.COMPLETADA)


def test_el_lote_final_incompleto_se_vuelca_al_vaciarse_la_cola() -> None:
    campana, cola, repo, smtp = _preparar(7)

    _worker(cola, repo, smtp, lote=50).drenar()

    assert repo.obtener(campana.id).enviados == 7
    assert repo.modificaciones == 1 + 1


def test_hasta_volcar_los_mensajes_siguen_sin_confirmar_en_la_cola() -> None:
    """Si el worker cae antes de volcar, el broker reentrega y no se pierde ningún conteo."""
    campana, cola, repo, smtp = _preparar(5)
    worker = _worker(cola, repo, smtp, lote=50, intervalo=999)
    worker.arrancar()

    for _ in range(3):
        worker.ciclo()

    assert len(cola._inflight) == 3  # noqa: SLF001  enviados pero sin confirmar
    assert repo.obtener(campana.id).enviados == 0
    worker.detener()  # al detenerse vuelca y confirma
    assert len(cola._inflight) == 0  # noqa: SLF001
    assert repo.obtener(campana.id).enviados == 3


def test_vuelca_cuando_se_alcanza_el_tamano_del_lote() -> None:
    campana, cola, repo, smtp = _preparar(10)
    worker = _worker(cola, repo, smtp, lote=4, intervalo=999)
    worker.arrancar()

    for _ in range(4):
        worker.ciclo()

    assert repo.obtener(campana.id).enviados == 4
    assert len(cola._inflight) == 0  # noqa: SLF001
    worker.detener()


def test_no_vuelca_un_mensaje_antes_de_completar_el_lote() -> None:
    campana, cola, repo, smtp = _preparar(10)
    worker = _worker(cola, repo, smtp, lote=4, intervalo=999)
    worker.arrancar()

    for _ in range(3):
        worker.ciclo()

    assert repo.obtener(campana.id).enviados == 0
    worker.detener()


def test_vuelca_por_tiempo_aunque_el_lote_no_este_completo() -> None:
    campana, cola, repo, smtp = _preparar(10)
    reloj = Reloj()
    worker = _worker(cola, repo, smtp, lote=50, intervalo=0.5, reloj=reloj)
    worker.arrancar()

    worker.ciclo()
    reloj.ahora += 0.4
    worker.ciclo()
    assert repo.obtener(campana.id).enviados == 0  # aún no pasó el intervalo
    reloj.ahora += 0.2  # 0.6 s desde el primer pendiente
    worker.ciclo()

    assert repo.obtener(campana.id).enviados == 3
    worker.detener()


def test_el_intervalo_cuenta_desde_el_primer_mensaje_pendiente() -> None:
    campana, cola, repo, smtp = _preparar(10)
    reloj = Reloj()
    worker = _worker(cola, repo, smtp, lote=50, intervalo=0.5, reloj=reloj)
    worker.arrancar()
    worker.ciclo()
    reloj.ahora += 0.6
    worker.ciclo()  # vuelca (2 mensajes)
    assert repo.obtener(campana.id).enviados == 2

    worker.ciclo()  # nuevo lote: el reloj de espera se reinicia
    reloj.ahora += 0.3
    worker.ciclo()

    assert repo.obtener(campana.id).enviados == 2  # 0.3 s < 0.5 s desde el nuevo primero
    worker.detener()


def test_los_fallos_se_cuentan_al_instante_sin_esperar_al_lote() -> None:
    smtp = SmtpEnMemoria(fallar_para={"0@x.com"})
    campana, cola, repo, smtp = _preparar(1, smtp=smtp)
    worker = WorkerNotificaciones(
        _config(),
        cola=cola,
        repositorio=repo,
        correo=smtp,
        max_intentos=1,
        volcado=PoliticaVolcado(lote=50, intervalo=999),
    )
    worker.arrancar()

    worker.ciclo()  # un único intento: va a la DLQ

    final = repo.obtener(campana.id)
    assert final.fallidos == 1
    assert final.estado is EstadoCampana.FALLIDA
    assert cola.profundidad_dlq(COLA_ENVIOS) == 1
    worker.detener()


def test_mensajes_de_dos_campanas_en_el_mismo_lote_se_cuentan_cada_uno_en_la_suya() -> None:
    padron = PadronEnMemoria(
        [ProductorMemoria(str(i), "fresa", "PUNO", f"{i}@x.com") for i in range(3)]
    )
    cola, repo, smtp = ColaEnMemoria(), RepositorioContador(), SmtpEnMemoria()
    crear = CrearCampana(padron, cola, repo)
    criterios = CriteriosSegmentacion(cultivo="fresa", regiones=("PUNO",))
    una = crear.ejecutar(nombre="A", plantilla="a", criterios=criterios, trace_id="t")
    otra = crear.ejecutar(nombre="B", plantilla="b", criterios=criterios, trace_id="t")

    _worker(cola, repo, smtp, lote=50).drenar()

    assert repo.obtener(una.id).enviados == 3
    assert repo.obtener(otra.id).enviados == 3
