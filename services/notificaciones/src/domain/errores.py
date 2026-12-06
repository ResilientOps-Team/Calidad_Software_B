from __future__ import annotations


class ErrorDominio(Exception):
    """Error de negocio del servicio de notificaciones."""


class NoImplementado(ErrorDominio):
    """Capacidad pendiente de una tarea posterior (NOT-03…NOT-04)."""


class CampanaNoEncontrada(ErrorDominio):
    """La campaña solicitada no existe."""


class CampanaInvalida(ErrorDominio):
    """Los datos de la campaña no cumplen las reglas del dominio."""


class TransicionInvalida(ErrorDominio):
    """La transición de estado de la campaña no está permitida."""


class PadronNoDisponible(ErrorDominio):
    """El padrón no responde (timeout, caído o circuito abierto)."""
