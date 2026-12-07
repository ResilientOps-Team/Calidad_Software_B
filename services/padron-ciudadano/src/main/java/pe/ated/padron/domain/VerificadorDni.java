package pe.ated.padron.domain;

/** Dígito verificador del DNI peruano (kata PAD-04). */
public final class VerificadorDni {

  private static final int[] PESOS = {3, 2, 7, 6, 5, 4, 3, 2};
  private static final int[] DIGITOS = {6, 7, 8, 9, 0, 1, 1, 2, 3, 4, 5};
  private static final String LETRAS = "KABCDEFGHIJ";

  private VerificadorDni() {}

  public static int digito(String dni) {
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
    throw new UnsupportedOperationException("pendiente");
  }
}
