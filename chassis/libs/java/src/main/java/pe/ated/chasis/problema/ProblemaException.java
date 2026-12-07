package pe.ated.chasis.problema;

import java.util.List;

/**
 * Error de negocio o de uso de la API que se responde como <em>Problem Details</em> (RFC 9457).
 *
 * <p>Los servicios la lanzan desde sus controladores o casos de uso; {@link ManejadorErrores} la
 * convierte en la respuesta {@code application/problem+json} con su {@code trace_id}.
 */
public class ProblemaException extends RuntimeException {

  private static final long serialVersionUID = 1L;

  /**
   * Una parte de la petición que falla, para los errores de validación (422).
   *
   * @param pointer parámetro o campo que falla
   * @param detail qué tiene de mal
   */
  public record Detalle(String pointer, String detail) {}

  private final int estado;
  private final transient List<Detalle> errores;

  public ProblemaException(int estado, String detalle) {
    this(estado, detalle, List.of());
  }

  public ProblemaException(int estado, String detalle, List<Detalle> errores) {
    super(detalle);
    this.estado = estado;
    this.errores = List.copyOf(errores);
  }

  /** Código HTTP de la respuesta. */
  public int estado() {
    return estado;
  }

  /** Detalle por parte de la petición; vacío si no aplica. */
  public List<Detalle> errores() {
    return errores;
  }
}
