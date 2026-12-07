package pe.ated.padron.application.fuentes;

/**
 * El archivo entero no sirve: está vacío, mal formado o no tiene las columnas de la fuente. A
 * diferencia de una fila inválida, esto sí detiene la importación. El mensaje es apto para
 * mostrarlo al usuario y nunca incluye contenido del archivo.
 */
public class CsvInvalidoException extends RuntimeException {

  private static final long serialVersionUID = 1L;

  public CsvInvalidoException(String mensaje) {
    super(mensaje);
  }

  public CsvInvalidoException(String mensaje, Throwable causa) {
    super(mensaje, causa);
  }
}
