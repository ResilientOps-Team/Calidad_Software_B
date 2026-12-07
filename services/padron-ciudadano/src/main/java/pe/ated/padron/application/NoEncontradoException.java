package pe.ated.padron.application;

/** Lo que se pidió no existe. El mensaje es apto para mostrarlo al usuario. */
public class NoEncontradoException extends RuntimeException {

  private static final long serialVersionUID = 1L;

  public NoEncontradoException(String mensaje) {
    super(mensaje);
  }
}
