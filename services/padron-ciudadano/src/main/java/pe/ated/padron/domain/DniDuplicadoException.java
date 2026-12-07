package pe.ated.padron.domain;

/**
 * Otra persona ya tiene ese DNI. Ocurre cuando dos importaciones crean a la misma persona a la vez;
 * quien la recibe vuelve a leer lo guardado y reintenta. El mensaje no incluye el DNI.
 */
public class DniDuplicadoException extends RuntimeException {

  private static final long serialVersionUID = 1L;

  public DniDuplicadoException(Throwable causa) {
    super("ya existe una persona con ese DNI", causa);
  }
}
