package pe.ated.padron.domain;

import java.util.Optional;

/** Limpieza del DNI tal como lo escriben las fuentes. */
public final class Dni {

  private static final int CIFRAS = 8;
  private static final int MINIMO_CIFRAS = 6;
  private static final String INVALIDO = "00000000";

  private Dni() {}

  /**
   * Un DNI limpio.
   *
   * @param valor ocho dígitos
   * @param rellenado {@code true} si la fuente había perdido ceros iniciales (se guardó como número)
   */
  public record Normalizado(String valor, boolean rellenado) {}

  /**
   * Interpreta el DNI de una fila.
   *
   * <p>Acepta ocho dígitos, de seis a siete dígitos a los que se les perdieron ceros iniciales
   * (se rellenan) y {@code NNNNNNNN-V} con su dígito verificador (que se comprueba). El mensaje de
   * la excepción nunca incluye el valor recibido: es un dato personal y acaba en respuestas y logs.
   *
   * @return vacío si la fila no trae DNI
   * @throws IllegalArgumentException si trae algo que no es un DNI
   */
  public static Optional<Normalizado> normalizar(String crudo) {
    if (crudo == null || crudo.isBlank()) {
      return Optional.empty();
    }
    String digitos = quitarVerificadorSiCorresponde(crudo.strip());
    exigirSoloDigitosEnRango(digitos);
    String valor = rellenarCeros(digitos);
    if (INVALIDO.equals(valor)) {
      throw new IllegalArgumentException("el DNI 00000000 no es válido");
    }
    return Optional.of(new Normalizado(valor, digitos.length() < CIFRAS));
  }

  /** Quita el sufijo {@code -V} tras comprobar el dígito verificador. */
  private static String quitarVerificadorSiCorresponde(String texto) {
    if (texto.length() != CIFRAS + 2 || texto.charAt(CIFRAS) != '-') {
      return texto;
    }
    if (!VerificadorDni.esValido(texto)) {
      throw new IllegalArgumentException("el dígito verificador del DNI no coincide");
    }
    return texto.substring(0, CIFRAS);
  }

  private static void exigirSoloDigitosEnRango(String texto) {
    if (!soloDigitosAscii(texto) || texto.length() < MINIMO_CIFRAS || texto.length() > CIFRAS) {
      throw new IllegalArgumentException("el DNI debe tener 8 dígitos");
    }
  }

  private static String rellenarCeros(String digitos) {
    return "0".repeat(CIFRAS - digitos.length()) + digitos;
  }

  private static boolean soloDigitosAscii(String texto) {
    for (int i = 0; i < texto.length(); i++) {
      char c = texto.charAt(i);
      if (c < '0' || c > '9') {
        return false;
      }
    }
    return true;
  }
}
