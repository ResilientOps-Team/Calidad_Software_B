package pe.ated.padron.domain;

import java.time.LocalDate;
import java.util.Map;
import java.util.Set;

/**
 * Una fila válida de una fuente, ya limpia y lista para consolidar.
 *
 * @param codigoOrigen identificador de la fila en la fuente (por ejemplo {@code MINAGRI-0000001})
 * @param dni ocho dígitos, o {@code null} si la fuente no lo trae
 * @param apellidoMaterno {@code null} si no vino
 * @param fechaNacimiento {@code null} si no vino
 * @param ubigeo código INEI de seis dígitos, o {@code null}
 * @param productor solo MINAGRI lo trae
 * @param datos la fila tal como vino (nombre de columna → valor), para el linaje
 * @param inconsistencias problemas detectados al limpiar la fila (insumo de {@code calidad-datos})
 */
public record RegistroFuente(
    Fuente fuente,
    String codigoOrigen,
    String dni,
    String nombres,
    String apellidoPaterno,
    String apellidoMaterno,
    LocalDate fechaNacimiento,
    String ubigeo,
    DatosProductor productor,
    Map<String, String> datos,
    Set<String> inconsistencias) {

  public RegistroFuente {
    if (fuente == null) {
      throw new IllegalArgumentException("la fuente es obligatoria");
    }
    if (esVacio(codigoOrigen)) {
      throw new IllegalArgumentException("el código de origen es obligatorio");
    }
    if (esVacio(nombres) || esVacio(apellidoPaterno)) {
      throw new IllegalArgumentException("los nombres y el apellido paterno son obligatorios");
    }
    datos = datos == null ? Map.of() : Map.copyOf(datos);
    inconsistencias = inconsistencias == null ? Set.of() : Set.copyOf(inconsistencias);
  }

  public boolean tieneDni() {
    return dni != null;
  }

  private static boolean esVacio(String texto) {
    return texto == null || texto.isBlank();
  }
}
