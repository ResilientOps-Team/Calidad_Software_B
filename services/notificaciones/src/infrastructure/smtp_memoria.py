from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field


class ErrorEnvio(Exception):
    """Fallo de envío SMTP (simulado o real)."""


@dataclass
class CorreoEnviado:
    destinatario: str
    asunto: str
    cuerpo: str


@dataclass
class SmtpEnMemoria:
    """Sustituto de Mailpit para tests. Puede forzar fallos y simular la latencia de envío."""

    enviados: list[CorreoEnviado] = field(default_factory=list)
    fallar_para: set[str] = field(default_factory=set)
    latencia: float = 0.0  # segundos que tarda cada envío (un SMTP real no es instantáneo)
    dormir: Callable[[float], None] = time.sleep

    def enviar(self, *, destinatario: str, asunto: str, cuerpo: str) -> None:
        if self.latencia > 0:
            self.dormir(self.latencia)
        if destinatario in self.fallar_para:
            raise ErrorEnvio(f"falló el envío a {destinatario}")
        self.enviados.append(
            CorreoEnviado(destinatario=destinatario, asunto=asunto, cuerpo=cuerpo)
        )
