from __future__ import annotations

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
    """Sustituto de Mailpit para tests. Puede forzar fallos."""

    enviados: list[CorreoEnviado] = field(default_factory=list)
    fallar_para: set[str] = field(default_factory=set)

    def enviar(self, *, destinatario: str, asunto: str, cuerpo: str) -> None:
        if destinatario in self.fallar_para:
            raise ErrorEnvio(f"falló el envío a {destinatario}")
        self.enviados.append(
            CorreoEnviado(destinatario=destinatario, asunto=asunto, cuerpo=cuerpo)
        )
