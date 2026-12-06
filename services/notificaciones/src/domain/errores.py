from __future__ import annotations


class ErrorDominio(Exception):
    """Error de negocio del servicio de notificaciones."""


class NoImplementado(ErrorDominio):
    """Capacidad pendiente de una tarea posterior (NOT-02…NOT-04)."""


class CampanaNoEncontrada(ErrorDominio):
    """La campaña solicitada no existe."""


class CampanaInvalida(ErrorDominio):
    """Los datos de la campaña no cumplen las reglas del dominio."""
