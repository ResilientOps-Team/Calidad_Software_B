package pe.ated.chasis.prueba;

import org.springframework.boot.SpringApplication;

/**
 * Levanta el servicio de prueba como un proceso real, para correrle la prueba de conformidad del
 * chasis ({@code chassis/tests}, PLT-11) con {@code tests/conformidad.sh}.
 */
public final class ServidorEjemplo {

  private ServidorEjemplo() {}

  public static void main(String[] args) {
    SpringApplication.run(AplicacionPrueba.class, args);
  }
}
