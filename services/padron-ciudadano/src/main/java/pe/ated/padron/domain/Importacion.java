package pe.ated.padron.domain;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

/**
 * La lectura de un CSV y su consolidación en personas.
 *
 * @param errores hasta {@value #MAXIMO_ERRORES} filas rechazadas
 * @param completadaEn {@code null} mientras la importación está pendiente
 */
public record Importacion(
    UUID id,
    Fuente fuente,
    Estado estado,
    int registrosLeidos,
    int registrosInvalidos,
    int ciudadanosNuevos,
    int duplicadosFusionados,
    List<ErrorFila> errores,
    Instant creadaEn,
    Instant completadaEn) {

  /** Cuántas filas rechazadas se detallan; el resto solo se cuenta. */
  public static final int MAXIMO_ERRORES = 100;

  /** Estado de la consolidación. */
  public enum Estado {
    /** Los registros se guardaron pero aún no se fusionaron (el motor no respondió). */
    PENDIENTE("pendiente"),
    COMPLETADA("completada");

    private final String valor;

    Estado(String valor) {
      this.valor = valor;
    }

    /** El texto que se guarda y se expone en la API. */
    public String valor() {
      return valor;
    }

    public static Estado deValor(String valor) {
      for (Estado estado : values()) {
        if (estado.valor.equals(valor)) {
          return estado;
        }
      }
      throw new IllegalArgumentException("estado de importación desconocido: " + valor);
    }
  }

  /**
   * Una fila rechazada.
   *
   * @param fila número de registro del CSV (la cabecera es la 1)
   */
  public record ErrorFila(int fila, String detalle) {}

  public Importacion {
    errores =
        List.copyOf(
            errores.size() > MAXIMO_ERRORES ? errores.subList(0, MAXIMO_ERRORES) : errores);
  }

  /** Una importación recién leída: todo guardado, nada consolidado. */
  public static Importacion nueva(
      UUID id,
      Fuente fuente,
      int registrosLeidos,
      int registrosInvalidos,
      List<ErrorFila> errores,
      Instant ahora) {
    return new Importacion(
        id,
        fuente,
        Estado.PENDIENTE,
        registrosLeidos,
        registrosInvalidos,
        0,
        0,
        errores,
        ahora,
        null);
  }

  /** La misma importación, ya consolidada. */
  public Importacion completada(int ciudadanosNuevos, int duplicadosFusionados, Instant ahora) {
    return new Importacion(
        id,
        fuente,
        Estado.COMPLETADA,
        registrosLeidos,
        registrosInvalidos,
        ciudadanosNuevos,
        duplicadosFusionados,
        errores,
        creadaEn,
        ahora);
  }

  public boolean estaPendiente() {
    return estado == Estado.PENDIENTE;
  }
}
