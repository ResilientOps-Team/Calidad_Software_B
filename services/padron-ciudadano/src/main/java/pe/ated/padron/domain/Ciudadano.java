package pe.ated.padron.domain;

import java.time.LocalDate;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;
import java.util.function.Function;

/**
 * Una persona del padrón, con el mejor valor que se conoce de cada dato.
 *
 * <p>El linaje (de qué registros salió cada dato) se guarda aparte, como {@link RegistroFuente}.
 */
public record Ciudadano(
    UUID id,
    String dni,
    String nombres,
    String apellidoPaterno,
    String apellidoMaterno,
    LocalDate fechaNacimiento,
    String ubigeo) {

  public Ciudadano {
    if (id == null) {
      throw new IllegalArgumentException("el id es obligatorio");
    }
    if (nombres == null
        || nombres.isBlank()
        || apellidoPaterno == null
        || apellidoPaterno.isBlank()) {
      throw new IllegalArgumentException("los nombres y el apellido paterno son obligatorios");
    }
  }

  /** Crea la persona a partir de los registros que se fusionaron en ella (al menos uno). */
  public static Ciudadano nuevo(UUID id, List<RegistroFuente> registros) {
    if (registros.isEmpty()) {
      throw new IllegalArgumentException("una persona necesita al menos un registro");
    }
    List<RegistroFuente> porPrioridad = registros.stream().sorted(PRIORIDAD).toList();
    // Los nombres más completos ("José Luis" gana a "José"); en empate, la fuente más confiable.
    RegistroFuente conMasNombres = porPrioridad.get(0);
    for (RegistroFuente registro : porPrioridad) {
      if (palabras(registro.nombres()) > palabras(conMasNombres.nombres())) {
        conMasNombres = registro;
      }
    }
    return new Ciudadano(
        id,
        primero(porPrioridad, RegistroFuente::dni),
        conMasNombres.nombres(),
        primero(porPrioridad, RegistroFuente::apellidoPaterno),
        primero(porPrioridad, RegistroFuente::apellidoMaterno),
        primero(porPrioridad, RegistroFuente::fechaNacimiento),
        primero(porPrioridad, RegistroFuente::ubigeo));
  }

  /** Completa los datos que faltan con los de nuevos registros; no cambia los que ya tiene. */
  public Ciudadano completarCon(List<RegistroFuente> registros) {
    List<RegistroFuente> porPrioridad = registros.stream().sorted(PRIORIDAD).toList();
    return new Ciudadano(
        id,
        dni != null ? dni : primero(porPrioridad, RegistroFuente::dni),
        nombres,
        apellidoPaterno,
        apellidoMaterno != null
            ? apellidoMaterno
            : primero(porPrioridad, RegistroFuente::apellidoMaterno),
        fechaNacimiento != null
            ? fechaNacimiento
            : primero(porPrioridad, RegistroFuente::fechaNacimiento),
        ubigeo != null ? ubigeo : primero(porPrioridad, RegistroFuente::ubigeo));
  }

  private static final Comparator<RegistroFuente> PRIORIDAD =
      Comparator.comparing(RegistroFuente::fuente).thenComparing(RegistroFuente::codigoOrigen);

  private static <T> T primero(List<RegistroFuente> registros, Function<RegistroFuente, T> campo) {
    return registros.stream().map(campo).filter(v -> v != null).findFirst().orElse(null);
  }

  private static int palabras(String texto) {
    return texto.strip().split("[\\p{Z}\\s]+").length;
  }
}
