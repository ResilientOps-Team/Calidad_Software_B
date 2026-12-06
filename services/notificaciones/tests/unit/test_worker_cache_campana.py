"""El worker lee cada campaña una vez, no una vez por mensaje.

Cada lectura es un viaje a la base. Solo necesita el nombre (asunto del correo) y saber si debe
iniciar la campaña, y ninguna de las dos cosas cambia mientras la campaña se envía.
"""

from __future__ import annotations

from uuid import UUID, uuid4

import pytest

from application.casos_uso import CrearCampana
from domain.campana import Campana, CriteriosSegmentacion
from domain.errores import CampanaNoEncontrada
from domain.mensaje import MensajeCampana
from infrastructure.cola_memoria import ColaEnMemoria
from infrastructure.config import Config
from infrastructure.padron_memoria import PadronEnMemoria, ProductorMemoria
from infrastructure.repositorio_memoria import RepositorioCampanasEnMemoria
from infrastructure.smtp_memoria import SmtpEnMemoria
from worker import WorkerNotificaciones


class RepositorioQueCuenta(RepositorioCampanasEnMemoria):
    def __init__(self) -> None:
        super().__init__()
        self.lecturas = 0
        self.modificaciones = 0

    def obtener(self, campana_id: UUID) -> Campana:
        self.lecturas += 1
        return super().obtener(campana_id)

    def modificar(self, campana_id, cambio):  # type: ignore[no-untyped-def]
        self.modificaciones += 1
        return super().modificar(campana_id, cambio)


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


def _crear_campanas(cola, repo, cantidades: list[int]) -> list[Campana]:  # type: ignore[no-untyped-def]
    criterios = CriteriosSegmentacion(cultivo="fresa", regiones=("PUNO",))
    campanas = []
    for i, cantidad in enumerate(cantidades):
        productores = [
            ProductorMemoria(f"{i}-{j}", "fresa", "PUNO", f"{i}-{j}@x.com")
            for j in range(cantidad)
        ]
        padron = PadronEnMemoria(productores)
        campanas.append(
            CrearCampana(padron, cola, repo).ejecutar(
                nombre=f"Campaña {i}", plantilla="hola", criterios=criterios, trace_id="t"
            )
        )
    return campanas


def _worker(cola, repo, smtp, **extra) -> WorkerNotificaciones:  # type: ignore[no-untyped-def]
    return WorkerNotificaciones(_config(), cola=cola, repositorio=repo, correo=smtp, **extra)


def test_cien_mensajes_de_una_campana_cuestan_una_sola_lectura() -> None:
    cola, repo, smtp = ColaEnMemoria(), RepositorioQueCuenta(), SmtpEnMemoria()
    _crear_campanas(cola, repo, [100])
    repo.lecturas = 0

    _worker(cola, repo, smtp).drenar()

    assert repo.lecturas == 1


def test_cada_campana_distinta_se_lee_una_vez() -> None:
    cola, repo, smtp = ColaEnMemoria(), RepositorioQueCuenta(), SmtpEnMemoria()
    _crear_campanas(cola, repo, [10, 10, 10])
    repo.lecturas = 0

    _worker(cola, repo, smtp).drenar()

    assert repo.lecturas == 3


def test_el_asunto_sigue_llevando_el_nombre_de_la_campana() -> None:
    cola, repo, smtp = ColaEnMemoria(), RepositorioQueCuenta(), SmtpEnMemoria()
    _crear_campanas(cola, repo, [3])

    _worker(cola, repo, smtp).drenar()

    assert {correo.asunto for correo in smtp.enviados} == {"Campaña: Campaña 0"}
    assert len(smtp.enviados) == 3


def test_la_campana_se_inicia_una_sola_vez_y_los_conteos_siguen_siendo_exactos() -> None:
    cola, repo, smtp = ColaEnMemoria(), RepositorioQueCuenta(), SmtpEnMemoria()
    (campana,) = _crear_campanas(cola, repo, [60])
    repo.modificaciones = 0

    _worker(cola, repo, smtp).drenar()

    final = repo.obtener(campana.id)
    assert final.enviados == 60
    assert final.iniciada_en is not None
    assert repo.modificaciones == 1 + 2  # iniciar + 2 volcados (50 y 10)


def test_una_campana_inexistente_sigue_fallando_y_no_se_guarda_en_el_cache() -> None:
    cola, repo, smtp = ColaEnMemoria(), RepositorioQueCuenta(), SmtpEnMemoria()
    fantasma = MensajeCampana(uuid4(), "P1", "p1@x.com", "hola")
    cola.publicar("notificaciones.envio", fantasma)
    worker = _worker(cola, repo, smtp)
    worker.arrancar()

    with pytest.raises(CampanaNoEncontrada):
        worker.ciclo()

    assert repo.lecturas == 1


def test_el_cache_tiene_limite_y_descarta_la_campana_menos_reciente() -> None:
    cola, repo, smtp = ColaEnMemoria(), RepositorioQueCuenta(), SmtpEnMemoria()
    a, b, c = _crear_campanas(cola, repo, [1, 1, 1])
    # Un mensaje de cada campaña, en orden A, B, C, A: con límite 2, A ya salió del caché.
    while cola.consumir("notificaciones.envio"):
        pass
    for campana in (a, b, c, a):
        cola.publicar("notificaciones.envio", MensajeCampana(campana.id, "x", "x@x.com", "hola"))
    repo.lecturas = 0

    _worker(cola, repo, smtp, campanas_en_cache=2).drenar()

    assert repo.lecturas == 4  # A, B, C y otra vez A


def test_un_envio_fallido_tampoco_vuelve_a_leer_la_campana() -> None:
    cola, repo = ColaEnMemoria(), RepositorioQueCuenta()
    _crear_campanas(cola, repo, [5])
    smtp = SmtpEnMemoria(fallar_para={f"0-{j}@x.com" for j in range(5)})
    repo.lecturas = 0

    _worker(cola, repo, smtp, max_intentos=3).drenar()

    assert repo.lecturas == 1  # 5 mensajes x 3 intentos, una sola lectura
