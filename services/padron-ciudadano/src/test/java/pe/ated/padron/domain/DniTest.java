package pe.ated.padron.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatIllegalArgumentException;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.NullSource;
import org.junit.jupiter.params.provider.ValueSource;

class DniTest {

  @ParameterizedTest
  @NullSource
  @ValueSource(strings = {"", "   "})
  void unaFilaSinDniDevuelveVacio(String crudo) {
    assertThat(Dni.normalizar(crudo)).isEmpty();
  }

  @Test
  void ochoDigitosSeConservan() {
    var dni = Dni.normalizar(" 01028718 ").orElseThrow();

    assertThat(dni.valor()).isEqualTo("01028718");
    assertThat(dni.rellenado()).isFalse();
  }

  @ParameterizedTest(name = "{0} → {1}")
  @CsvSource({"1340220, 01340220", "340220, 00340220", "1028718, 01028718"})
  void rellenaLosCerosQueLaFuenteHabiaPerdido(String crudo, String esperado) {
    var dni = Dni.normalizar(crudo).orElseThrow();

    assertThat(dni.valor()).isEqualTo(esperado);
    assertThat(dni.rellenado()).isTrue();
  }

  @ParameterizedTest
  @ValueSource(strings = {"42388604-3", "42388604-H", "42388604-h"})
  void aceptaElDniConSuVerificadorCorrecto(String crudo) {
    var dni = Dni.normalizar(crudo).orElseThrow();

    assertThat(dni.valor()).isEqualTo("42388604");
    assertThat(dni.rellenado()).isFalse();
  }

  @ParameterizedTest
  @ValueSource(strings = {"42388604-4", "42388604-A"})
  void rechazaUnVerificadorIncorrecto(String crudo) {
    assertThatIllegalArgumentException()
        .isThrownBy(() -> Dni.normalizar(crudo))
        .withMessage("el dígito verificador del DNI no coincide");
  }

  @ParameterizedTest
  @ValueSource(
      strings = {"12345", "123456789", "1234567a", "12.345.678", "abcdefgh", "٣٤٥٦٧٨٩٠", "00000000"})
  void rechazaLoQueNoEsUnDni(String crudo) {
    assertThatIllegalArgumentException().isThrownBy(() -> Dni.normalizar(crudo));
  }

  @Test
  void elMensajeDeErrorNuncaIncluyeElValorRecibido() {
    assertThatIllegalArgumentException()
        .isThrownBy(() -> Dni.normalizar("12345X78"))
        .satisfies(e -> assertThat(e.getMessage()).doesNotContain("12345"));
    assertThatIllegalArgumentException()
        .isThrownBy(() -> Dni.normalizar("42388604-4"))
        .satisfies(e -> assertThat(e.getMessage()).doesNotContain("42388604"));
  }
}
