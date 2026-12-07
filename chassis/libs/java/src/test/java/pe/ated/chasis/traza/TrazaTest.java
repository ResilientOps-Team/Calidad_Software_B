package pe.ated.chasis.traza;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.NullAndEmptySource;
import org.junit.jupiter.params.provider.ValueSource;

class TrazaTest {

  private static final String VALIDO = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01";

  @Test
  void respetaUnTraceparentValido() {
    Optional<Traza> traza = Traza.analizar(VALIDO);

    assertThat(traza).isPresent();
    assertThat(traza.get().traceId()).isEqualTo("4bf92f3577b34da6a3ce929d0e0e4736");
    assertThat(traza.get().parentId()).isEqualTo("00f067aa0ba902b7");
    assertThat(traza.get().flags()).isEqualTo("01");
  }

  @Test
  void ignoraLosEspaciosAlrededorDeLaCabecera() {
    assertThat(Traza.analizar("  " + VALIDO + " ")).isPresent();
  }

  @Test
  void aceptaUnaVersionFuturaConCamposAdicionales() {
    assertThat(Traza.analizar(VALIDO.replaceFirst("^00", "01") + "-extra")).isPresent();
  }

  @ParameterizedTest
  @NullAndEmptySource
  @ValueSource(
      strings = {
        "basura",
        "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7",
        "ff-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01",
        "00-00000000000000000000000000000000-00f067aa0ba902b7-01",
        "00-4bf92f3577b34da6a3ce929d0e0e4736-0000000000000000-01",
        "00-4BF92F3577B34DA6A3CE929D0E0E4736-00f067aa0ba902b7-01",
        "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01-extra",
        "00-4bf92f3577b34da6a3ce929d0e0e47-00f067aa0ba902b7-01"
      })
  void ignoraUnTraceparentInvalido(String cabecera) {
    assertThat(Traza.analizar(cabecera)).isEmpty();
  }

  @Test
  void nuevaGeneraIdentificadoresValidosYDistintos() {
    Traza a = Traza.nueva();
    Traza b = Traza.nueva();

    assertThat(a.traceId()).matches("[0-9a-f]{32}").isNotEqualTo("0".repeat(32));
    assertThat(a.parentId()).matches("[0-9a-f]{16}");
    assertThat(a.flags()).isEqualTo("01");
    assertThat(a.traceId()).isNotEqualTo(b.traceId());
    assertThat(Traza.analizar(a.encabezado())).contains(a);
  }

  @Test
  void hijoConservaElTraceIdYCambiaElTramo() {
    Traza padre = Traza.analizar(VALIDO).orElseThrow();

    Traza hijo = padre.hijo();

    assertThat(hijo.traceId()).isEqualTo(padre.traceId());
    assertThat(hijo.parentId()).isNotEqualTo(padre.parentId()).matches("[0-9a-f]{16}");
    assertThat(hijo.flags()).isEqualTo(padre.flags());
  }

  @Test
  void elEncabezadoTieneElFormatoDeW3c() {
    assertThat(Traza.analizar(VALIDO).orElseThrow().encabezado()).isEqualTo(VALIDO);
  }

  @Test
  void nuevoTraceIdTiene32CaracteresHexadecimales() {
    assertThat(Traza.nuevoTraceId()).matches("[0-9a-f]{32}");
  }
}
