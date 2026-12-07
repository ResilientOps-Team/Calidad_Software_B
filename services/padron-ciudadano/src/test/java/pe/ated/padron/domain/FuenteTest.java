package pe.ated.padron.domain;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Arrays;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.NullSource;
import org.junit.jupiter.params.provider.ValueSource;

class FuenteTest {

  @ParameterizedTest
  @CsvSource({"MINSA, MINSA", "minagri, MINAGRI", "'  Produce ', PRODUCE"})
  void interpretaElNombreSinImportarMayusculasNiEspacios(String texto, Fuente esperada) {
    assertThat(Fuente.desdeTexto(texto)).contains(esperada);
  }

  @ParameterizedTest
  @NullSource
  @ValueSource(strings = {"", "RENIEC", "MINSA2"})
  void devuelveVacioSiNoEsUnaFuenteConocida(String texto) {
    assertThat(Fuente.desdeTexto(texto)).isEmpty();
  }

  @Test
  void elOrdenEsLaPrioridadDeSusDatos() {
    assertThat(Arrays.asList(Fuente.values()))
        .containsExactly(Fuente.MINSA, Fuente.PRODUCE, Fuente.MINAGRI);
  }
}
