package pe.ated.padron.domain;

/** El motor de coincidencias no respondió: la importación queda pendiente, no falla. */
public class MotorNoDisponibleException extends RuntimeException {

  private static final long serialVersionUID = 1L;

  public MotorNoDisponibleException(String mensaje, Throwable causa) {
    super(mensaje, causa);
  }

  public MotorNoDisponibleException(String mensaje) {
    super(mensaje);
  }
}
