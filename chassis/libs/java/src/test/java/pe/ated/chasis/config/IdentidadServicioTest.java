package pe.ated.chasis.config;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;
import org.junit.jupiter.api.Test;

class IdentidadServicioTest {

  @Test
  void leeNombreVersionYNodoDelEntorno() {
    IdentidadServicio identidad =
        IdentidadServicio.desdeEntorno(
            Map.of(
                "ATED_SERVICE_NAME", "padron-ciudadano",
                "ATED_SERVICE_VERSION", "0.1.0",
                "ATED_NODO", "centro"),
            "9.9.9");

    assertThat(identidad)
        .isEqualTo(new IdentidadServicio("padron-ciudadano", "0.1.0", "centro"));
  }

  @Test
  void sinVersionEnElEntornoUsaLaDelBuild() {
    IdentidadServicio identidad =
        IdentidadServicio.desdeEntorno(Map.of("ATED_SERVICE_NAME", "x"), "0.3.0");

    assertThat(identidad.version()).isEqualTo("0.3.0");
  }

  @Test
  void unaVersionEnBlancoEnElEntornoTambienUsaLaDelBuild() {
    IdentidadServicio identidad =
        IdentidadServicio.desdeEntorno(Map.of("ATED_SERVICE_VERSION", "  "), "0.3.0");

    assertThat(identidad.version()).isEqualTo("0.3.0");
  }

  @Test
  void lasVariablesAusentesQuedanComoDesconocido() {
    IdentidadServicio identidad = IdentidadServicio.desdeEntorno(Map.of(), null);

    assertThat(identidad.servicio()).isEqualTo(IdentidadServicio.DESCONOCIDO);
    assertThat(identidad.version()).isEqualTo(IdentidadServicio.DESCONOCIDO);
    assertThat(identidad.nodo()).isEqualTo(IdentidadServicio.DESCONOCIDO);
  }

  @Test
  void quitaLosEspaciosDeLosValores() {
    assertThat(new IdentidadServicio(" a ", " 1 ", " n ")).isEqualTo(new IdentidadServicio("a", "1", "n"));
  }

  @Test
  void cargarNuncaDevuelveValoresNulos() {
    IdentidadServicio identidad = IdentidadServicio.cargar();

    assertThat(identidad.servicio()).isNotBlank();
    assertThat(identidad.version()).isNotBlank();
    assertThat(identidad.nodo()).isNotBlank();
  }

  @Test
  void sinBuildInfoNoHayVersionDelBuild() {
    assertThat(IdentidadServicio.versionDelBuild()).isNull();
  }
}
