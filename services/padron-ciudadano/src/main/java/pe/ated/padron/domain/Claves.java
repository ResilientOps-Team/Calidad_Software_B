package pe.ated.padron.domain;

import java.text.Normalizer;
import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;

/**
 * Las claves con que se comparan el cultivo y la región al filtrar productores: sin distinguir
 * mayúsculas ni tildes ("Maíz", "MAIZ" y "maiz" son el mismo cultivo).
 */
public final class Claves {

  private static final Pattern MARCAS = Pattern.compile("\\p{M}+");
  private static final Pattern ESPACIOS = Pattern.compile("[\\p{Z}\\s]+");

  private Claves() {}

  /** Minúsculas, sin tildes y con un solo espacio entre palabras; vacía si no hay texto. */
  public static String cultivo(String texto) {
    return normalizar(texto).toLowerCase(Locale.ROOT);
  }

  /** Mayúsculas, sin tildes y con un solo espacio entre palabras; vacía si no hay texto. */
  public static String region(String texto) {
    return normalizar(texto).toUpperCase(Locale.ROOT);
  }

  /** Separa una lista de regiones ("puno, Cusco") y normaliza cada una; ignora las vacías. */
  public static List<String> regiones(String lista) {
    if (lista == null) {
      return List.of();
    }
    return List.of(lista.split(",")).stream()
        .map(Claves::region)
        .filter(region -> !region.isEmpty())
        .distinct()
        .toList();
  }

  private static String normalizar(String texto) {
    if (texto == null) {
      return "";
    }
    String sinTildes = MARCAS.matcher(Normalizer.normalize(texto, Normalizer.Form.NFD)).replaceAll("");
    return ESPACIOS.matcher(sinTildes).replaceAll(" ").strip();
  }
}
