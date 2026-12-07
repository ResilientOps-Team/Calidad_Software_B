class ErrorDominio(Exception):
    pass


class EventoInvalido(ErrorDominio):
    pass


class EventoNoEncontrado(ErrorDominio):
    pass


class PublicacionFallida(ErrorDominio):
    """El broker no confirmó la publicación de `evento.registrado` (EVT-10)."""
