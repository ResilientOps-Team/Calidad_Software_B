package pe.ated.padron.domain;

/** Dígito verificador del DNI peruano (kata PAD-04). */
public final class VerificadorDni {

  private static final int[] PESOS = {3, 2, 7, 6, 5, 4, 3, 2};
  private static final int[] DIGITOS = {6, 7, 8, 9, 0, 1, 1, 2, 3, 4, 5};
  private static final String LETRAS = "KABCDEFGHIJ";

  private VerificadorDni() {}

  public static int digito(String dni) {
    validar(dni);
    int suma = 0;
    for (int i = 0; i < PESOS.length; i++) {
      suma += (dni.charAt(i) - '0') * PESOS[i];
    }
    int clave = 11 - suma % 11;
    if (clave == 11) {
      clave = 0;
    }
    return DIGITOS[clave];
  }

  public static char letra(String dni) {
    validar(dni);
    int suma = 0;
    for (int i = 0; i < PESOS.length; i++) {
      suma += (dni.charAt(i) - '0') * PESOS[i];
    }
    int clave = 11 - suma % 11;
    if (clave == 11) {
      clave = 0;
    }
    return LETRAS.charAt(clave);
  }

  public static boolean esValido(String dniConVerificador) {
    if (dniConVerificador == null
        || dniConVerificador.length() != 10
        || dniConVerificador.charAt(8) != '-') {
      return false;
    }
    String dni = dniConVerificador.substring(0, 8);
    try {
      validar(dni);
    } catch (IllegalArgumentException e) {
      return false;
    }
    char verificador = Character.toUpperCase(dniConVerificador.charAt(9));
    return verificador == (char) ('0' + digito(dni)) || verificador == letra(dni);
  }

  private static void validar(String dni) {
    if (dni == null || dni.length() != 8) {
      throw new IllegalArgumentException("el DNI debe tener 8 dígitos");
    }
    for (int i = 0; i < dni.length(); i++) {
      char c = dni.charAt(i);
      if (c < '0' || c > '9') {
        throw new IllegalArgumentException("el DNI solo admite los dígitos 0-9");
      }
    }
  }
}
