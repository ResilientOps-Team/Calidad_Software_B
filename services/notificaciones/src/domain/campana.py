from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from domain.errores import CampanaInvalida, TransicionInvalida


class EstadoCampana(StrEnum):
    BORRADOR = "borrador"
    EN_COLA = "en_cola"
    ENVIANDO = "enviando"
    EN_ESPERA = "en_espera"
    COMPLETADA = "completada"
    FALLIDA = "fallida"


_TRANSICIONES: dict[EstadoCampana, frozenset[EstadoCampana]] = {
    EstadoCampana.BORRADOR: frozenset({EstadoCampana.EN_COLA, EstadoCampana.EN_ESPERA}),
    EstadoCampana.EN_COLA: frozenset({EstadoCampana.ENVIANDO, EstadoCampana.EN_ESPERA}),
    EstadoCampana.ENVIANDO: frozenset(
        {EstadoCampana.EN_ESPERA, EstadoCampana.COMPLETADA, EstadoCampana.FALLIDA}
    ),
    EstadoCampana.EN_ESPERA: frozenset(
        {EstadoCampana.EN_COLA, EstadoCampana.ENVIANDO, EstadoCampana.FALLIDA}
    ),
    EstadoCampana.COMPLETADA: frozenset(),
    EstadoCampana.FALLIDA: frozenset(),
}


def _con_utc(momento: datetime) -> datetime:
    """Los instantes sin zona horaria se interpretan como UTC."""
    return momento if momento.tzinfo is not None else momento.replace(tzinfo=UTC)


@dataclass(frozen=True)
class CriteriosSegmentacion:
    cultivo: str
    regiones: tuple[str, ...]

    def __post_init__(self) -> None:
        cultivo = self.cultivo.strip()
        if not cultivo:
            raise CampanaInvalida("el cultivo no puede estar vacío")
        regiones = tuple(r.strip().upper() for r in self.regiones if r.strip())
        if not regiones:
            raise CampanaInvalida("debe indicar al menos una región")
        object.__setattr__(self, "cultivo", cultivo.casefold())
        object.__setattr__(self, "regiones", regiones)


@dataclass
class Campana:
    """Campaña masiva: criterios, plantilla, estados, avance y throughput."""

    nombre: str
    plantilla: str
    criterios: CriteriosSegmentacion
    id: UUID = field(default_factory=uuid4)
    estado: EstadoCampana = EstadoCampana.BORRADOR
    total: int = 0
    enviados: int = 0
    fallidos: int = 0
    iniciada_en: datetime | None = None
    finalizada_en: datetime | None = None
    trace_id: str | None = None

    def __post_init__(self) -> None:
        if not self.nombre.strip():
            raise CampanaInvalida("el nombre no puede estar vacío")
        if not self.plantilla.strip():
            raise CampanaInvalida("la plantilla no puede estar vacía")
        if self.total < 0 or self.enviados < 0 or self.fallidos < 0:
            raise CampanaInvalida("los contadores no pueden ser negativos")
        self.nombre = self.nombre.strip()
        self.plantilla = self.plantilla.strip()

    @classmethod
    def crear(
        cls,
        *,
        nombre: str,
        plantilla: str,
        criterios: CriteriosSegmentacion,
        trace_id: str | None = None,
    ) -> Campana:
        return cls(
            nombre=nombre,
            plantilla=plantilla,
            criterios=criterios,
            trace_id=trace_id,
        )

    @property
    def procesados(self) -> int:
        return self.enviados + self.fallidos

    @property
    def avance(self) -> float:
        """Proporción [0, 1] de mensajes procesados sobre el total."""
        if self.total <= 0:
            return 0.0
        return min(self.procesados / self.total, 1.0)

    def mensajes_por_segundo(self, ahora: datetime | None = None) -> float:
        """Throughput observado desde que inició el envío."""
        if self.iniciada_en is None or self.procesados == 0:
            return 0.0
        fin = ahora if ahora is not None else (self.finalizada_en or datetime.now(UTC))
        segundos = (_con_utc(fin) - _con_utc(self.iniciada_en)).total_seconds()
        return self.procesados / segundos if segundos > 0 else 0.0

    def _transicionar(self, destino: EstadoCampana) -> None:
        permitidos = _TRANSICIONES[self.estado]
        if destino not in permitidos:
            raise TransicionInvalida(
                f"no se puede pasar de {self.estado.value} a {destino.value}"
            )
        self.estado = destino

    def encolar(self, total: int) -> None:
        if total <= 0:
            raise CampanaInvalida("el total de destinatarios debe ser mayor que 0")
        self._transicionar(EstadoCampana.EN_COLA)
        self.total = total
        self.enviados = 0
        self.fallidos = 0
        self.iniciada_en = None
        self.finalizada_en = None

    def iniciar_envio(self, ahora: datetime | None = None) -> None:
        self._transicionar(EstadoCampana.ENVIANDO)
        self.iniciada_en = ahora or datetime.now(UTC)
        self.finalizada_en = None

    def marcar_en_espera(self) -> None:
        """Padrón u otra dependencia caída (NOT-07)."""
        self._transicionar(EstadoCampana.EN_ESPERA)

    def reanudar_cola(self) -> None:
        self._transicionar(EstadoCampana.EN_COLA)

    def registrar_envio(self) -> None:
        if self.estado != EstadoCampana.ENVIANDO:
            raise TransicionInvalida("solo se registran envíos en estado enviando")
        if self.procesados >= self.total:
            raise CampanaInvalida("la campaña ya procesó todos los mensajes")
        self.enviados += 1
        self._cerrar_si_termina()

    def registrar_fallo(self) -> None:
        if self.estado != EstadoCampana.ENVIANDO:
            raise TransicionInvalida("solo se registran fallos en estado enviando")
        if self.procesados >= self.total:
            raise CampanaInvalida("la campaña ya procesó todos los mensajes")
        self.fallidos += 1
        self._cerrar_si_termina()

    def registrar_resultados(self, *, enviados: int = 0, fallidos: int = 0) -> None:
        """Suma varios resultados de una vez (el worker los vuelca por lotes).

        Con entrega al menos una vez, un mensaje reentregado puede contarse dos veces. Lo que
        excede el total se ignora (primero los envíos) para no tumbar al worker.
        """
        if self.estado != EstadoCampana.ENVIANDO:
            raise TransicionInvalida("solo se registran resultados en estado enviando")
        if enviados < 0 or fallidos < 0:
            raise CampanaInvalida("los resultados no pueden ser negativos")
        restante = self.total - self.procesados
        enviados = min(enviados, restante)
        fallidos = min(fallidos, restante - enviados)
        self.enviados += enviados
        self.fallidos += fallidos
        self._cerrar_si_termina()

    def marcar_fallida(self) -> None:
        self._transicionar(EstadoCampana.FALLIDA)
        self.finalizada_en = datetime.now(UTC)

    def _cerrar_si_termina(self) -> None:
        if self.procesados < self.total:
            return
        if self.enviados == 0 and self.fallidos > 0:
            self.estado = EstadoCampana.FALLIDA
        else:
            self.estado = EstadoCampana.COMPLETADA
        self.finalizada_en = datetime.now(UTC)
