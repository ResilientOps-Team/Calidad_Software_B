package pe.ated.padron.application.fuentes;

import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.text.Normalizer;
import java.util.Locale;
import java.util.regex.Pattern;

/** Decodificación y limpieza de texto de los CSV. */
final class TextoCsv {

  /** Espacios de cualquier tipo, incluido el espacio de no separación (U+00A0). */
  private static final Pattern ESPACIOS = Pattern.compile("[\\p{Z}\\s]+");

  private static final Pattern MARCAS = Pattern.compile("\\p{M}+");

  private TextoCsv() {}

  /**
   * Convierte los bytes del archivo en texto. Quita el BOM de UTF-8 (lo escribe Excel) y decodifica
   * como UTF-8; si el archivo no es UTF-8 válido, lo toma como ISO-8859-1, que es como exporta
   * PRODUCE y cuyos 256 bytes siempre tienen significado.
   */
  static String decodificar(byte[] bytes) {
    int inicio = tieneBomUtf8(bytes) ? 3 : 0;
    try {
      return StandardCharsets.UTF_8
          .newDecoder()
          .onMalformedInput(CodingErrorAction.REPORT)
          .onUnmappableCharacter(CodingErrorAction.REPORT)
          .decode(ByteBuffer.wrap(bytes, inicio, bytes.length - inicio))
          .toString();
    } catch (CharacterCodingException e) {
      return new String(bytes, inicio, bytes.length - inicio, StandardCharsets.ISO_8859_1);
    }
  }

  private static boolean tieneBomUtf8(byte[] bytes) {
    return bytes.length >= 3
        && (bytes[0] & 0xFF) == 0xEF
        && (bytes[1] & 0xFF) == 0xBB
        && (bytes[2] & 0xFF) == 0xBF;
  }

  /** Quita los espacios de los extremos y reduce los repetidos; {@code null} si queda vacío. */
  static String limpiar(String crudo) {
    if (crudo == null) {
      return null;
    }
    String limpio = ESPACIOS.matcher(crudo.strip()).replaceAll(" ").strip();
    return limpio.isEmpty() ? null : limpio;
  }

  /** {@code true} si el texto tenía espacios al inicio o al final, o dos seguidos. */
  static boolean tieneEspaciosExtra(String crudo) {
    String limpio = limpiar(crudo);
    return limpio != null && !limpio.equals(crudo);
  }

  /** Clave para comparar nombres de lugares: mayúsculas, sin tildes (la Ñ pasa a N). */
  static String claveDeLugar(String texto) {
    String limpio = limpiar(texto);
    if (limpio == null) {
      return "";
    }
    return sinTildes(limpio).toUpperCase(Locale.ROOT);
  }

  /** Nombre de columna comparable: minúsculas, sin tildes y con guiones bajos. */
  static String claveDeColumna(String nombre) {
    String limpio = limpiar(nombre);
    if (limpio == null) {
      return "";
    }
    return sinTildes(limpio).toLowerCase(Locale.ROOT).replace(' ', '_');
  }

  private static String sinTildes(String texto) {
    return MARCAS.matcher(Normalizer.normalize(texto, Normalizer.Form.NFD)).replaceAll("");
  }
}
