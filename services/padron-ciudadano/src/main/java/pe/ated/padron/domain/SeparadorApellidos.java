package pe.ated.padron.domain;

import java.text.Normalizer;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * Separa los apellidos que una fuente guarda juntos ("ROJAS DEL CASTILLO"). Las partículas
 * ({@code DE}, {@code DEL}, {@code LA}, {@code SAN}…) se pegan a la palabra que les sigue, así que
 * "DE LA CRUZ GARCIA" es paterno "DE LA CRUZ" y materno "GARCIA".
 *
 * <p>Con tres o más palabras no hay forma de saber dónde termina el paterno: se toma la primera
 * como paterno y el resto como materno.
 */
public final class SeparadorApellidos {

  /** Espacios de cualquier tipo, incluido el espacio de no separación (U+00A0). */
  private static final Pattern ESPACIOS = Pattern.compile("[\\p{Z}\\s]+");

  private static final Pattern MARCAS = Pattern.compile("\\p{M}+");

  private static final Set<String> PARTICULAS =
      Set.of("DE", "DEL", "LA", "LAS", "LOS", "SAN", "SANTA", "Y", "VAN", "VON", "DA", "DI");

  private SeparadorApellidos() {}

  /**
   * @param paterno siempre con valor
   * @param materno {@code null} si el texto tiene un solo apellido
   */
  public record Apellidos(String paterno, String materno) {}

  /** Separa un texto con uno o más apellidos; el texto no puede estar vacío. */
  public static Apellidos separar(String apellidos) {
    List<String> palabras = palabras(apellidos);
    if (palabras.isEmpty()) {
      throw new IllegalArgumentException("no hay apellidos que separar");
    }
    if (palabras.size() == 1) {
      return new Apellidos(palabras.get(0), null);
    }
    return new Apellidos(palabras.get(0), String.join(" ", palabras.subList(1, palabras.size())));
  }

  /** Cuántos apellidos distintos hay en el texto, contando "DE LA CRUZ" como uno solo. */
  public static int contar(String apellidos) {
    return palabras(apellidos).size();
  }

  private static List<String> palabras(String texto) {
    List<String> palabras = new ArrayList<>();
    StringBuilder particulas = new StringBuilder();
    for (String ficha : ESPACIOS.split(texto.strip())) {
      if (ficha.isEmpty()) {
        continue;
      }
      if (esParticula(ficha)) {
        particulas.append(ficha).append(' ');
      } else {
        palabras.add(particulas + ficha);
        particulas.setLength(0);
      }
    }
    if (particulas.length() > 0) {
      // Una partícula al final ("ROJAS DE") no encabeza nada: se queda con la palabra anterior.
      String sueltas = particulas.toString().strip();
      if (palabras.isEmpty()) {
        palabras.add(sueltas);
      } else {
        int ultima = palabras.size() - 1;
        palabras.set(ultima, palabras.get(ultima) + " " + sueltas);
      }
    }
    return palabras;
  }

  private static boolean esParticula(String ficha) {
    String sinTildes =
        MARCAS.matcher(Normalizer.normalize(ficha, Normalizer.Form.NFD)).replaceAll("");
    return PARTICULAS.contains(sinTildes.toUpperCase(Locale.ROOT));
  }
}
