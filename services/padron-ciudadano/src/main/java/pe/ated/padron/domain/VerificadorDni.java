package pe.ated.padron.domain;

/**
 * Dígito verificador del DNI peruano (kata PAD-04).
 *
 * <p>Algoritmo: cada una de las 8 cifras se multiplica por 3, 2, 7, 6, 5, 4, 3 y 2; la clave es
 * {@code 11 - (suma mod 11)}, con 11 convertido en 0; y la clave se busca en una tabla que da el
 * dígito o, para los DNI que lo traen así, la letra.
 *
 * <p>RENIEC no publica este algoritmo: es el que difunde la comunidad. Por eso el padrón solo lo
 * usa para validar un DNI que llega con su verificador ({@code 42388604-3}); nunca descarta un
 * registro por no traerlo, porque ninguna de las tres fuentes lo incluye.
 */
public final class VerificadorDni {

  private static final int CIFRAS = 8;
  private static final int[] PESOS = {3, 2, 7, 6, 5, 4, 3, 2};
  private static final int[] DIGITOS = {6, 7, 8, 9, 0, 1, 1, 2, 3, 4, 5};
  private static final String LETRAS = "KABCDEFGHIJ";

  private VerificadorDni() {}

  /**
   * Dígito verificador de un DNI de 8 cifras.
   *
   * @throws IllegalArgumentException si {@code dni} no son exactamente 8 dígitos ASCII
   */
  public static int digito(String dni) {
    return DIGITOS[clave(dni)];
  }

  /**
   * Letra verificadora de un DNI de 8 cifras.
   *
   * @throws IllegalArgumentException si {@code dni} no son exactamente 8 dígitos ASCII
   */
  public static char letra(String dni) {
    return LETRAS.charAt(clave(dni));
  }

  /**
   * Indica si el texto tiene la forma {@code NNNNNNNN-V} y {@code V} es el dígito o la letra
   * (en mayúscula o minúscula) que le corresponde a esas 8 cifras.
   */
  public static boolean esValido(String dniConVerificador) {
    if (dniConVerificador == null
        || dniConVerificador.length() != CIFRAS + 2
        || dniConVerificador.charAt(CIFRAS) != '-') {
      return false;
    }
    String dni = dniConVerificador.substring(0, CIFRAS);
    if (!sonOchoDigitos(dni)) {
      return false;
    }
    char verificador = Character.toUpperCase(dniConVerificador.charAt(CIFRAS + 1));
    return verificador == (char) ('0' + digito(dni)) || verificador == letra(dni);
  }

  private static int clave(String dni) {
    if (!sonOchoDigitos(dni)) {
      throw new IllegalArgumentException("el DNI debe tener exactamente 8 dígitos (0-9)");
    }
    int suma = 0;
    for (int i = 0; i < CIFRAS; i++) {
      suma += (dni.charAt(i) - '0') * PESOS[i];
    }
    return (11 - suma % 11) % 11;
  }

  private static boolean sonOchoDigitos(String texto) {
    if (texto == null || texto.length() != CIFRAS) {
      return false;
    }
    for (int i = 0; i < CIFRAS; i++) {
      char c = texto.charAt(i);
      if (c < '0' || c > '9') {
        return false;
      }
    }
    return true;
  }
}
