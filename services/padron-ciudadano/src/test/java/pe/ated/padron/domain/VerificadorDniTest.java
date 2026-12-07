package pe.ated.padron.domain;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;

class VerificadorDniTest {

  @Test
  void elDniTodoCerosTieneDigitoSeis() {
    assertThat(VerificadorDni.digito("00000000")).isEqualTo(6);
  }
}
