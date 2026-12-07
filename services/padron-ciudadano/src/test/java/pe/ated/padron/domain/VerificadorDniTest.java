package pe.ated.padron.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatIllegalArgumentException;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.NullSource;
import org.junit.jupiter.params.provider.ValueSource;

class VerificadorDniTest {

  @Test
  void elDniTodoCerosTieneDigitoSeis() {
    assertThat(VerificadorDni.digito("00000000")).isEqualTo(6);
  }

  // Suma ponderada (pesos 3 2 7 6 5 4 3 2), 11 - (suma mod 11) y búsqueda en la tabla.
  @ParameterizedTest(name = "{0} → {1}")
  @CsvSource({
    "00000001, 4", // suma 2   → 11 - 2  = 9
    "00000002, 2", // suma 4   → 11 - 4  = 7
    "00000003, 1", // suma 6   → 11 - 6  = 5
    "00000004, 9", // suma 8   → 11 - 8  = 3
    "00000005, 7", // suma 10  → 11 - 10 = 1
    "00000006, 5", // suma 12  → 11 - 1  = 10
    "00000007, 3", // suma 14  → 11 - 3  = 8
    "00000008, 1", // suma 16  → 11 - 5  = 6
    "00000009, 0", // suma 18  → 11 - 7  = 4
    "00000030, 8", // suma 9   → 11 - 9  = 2
    "42388604, 3", // suma 157 → 11 - 3  = 8
    "46027897, 5", // suma 144 → 11 - 1  = 10
  })
  void calculaElDigitoConLaSumaPonderadaYLaTabla(String dni, int esperado) {
    assertThat(VerificadorDni.digito(dni)).isEqualTo(esperado);
  }

  // Algunos DNI traen una letra en lugar del dígito: misma clave, otra fila de la tabla.
  @ParameterizedTest(name = "{0} → {1}")
  @CsvSource({
    "00000000, K",
    "00000001, I",
    "00000002, G",
    "00000003, E",
    "00000004, C",
    "00000005, A",
    "00000006, J",
    "00000007, H",
    "00000008, F",
    "00000009, D",
    "00000030, B",
    "42388604, H",
  })
  void calculaLaLetraConLaMismaClave(String dni, char esperada) {
    assertThat(VerificadorDni.letra(dni)).isEqualTo(esperada);
  }

  @ParameterizedTest
  @NullSource
  @ValueSource(strings = {"", "1234567", "123456789", "1234567a", " 2345678", "1234567-", "٣٤٥٦٧٨٩٠"})
  void rechazaLoQueNoSonOchoDigitosAscii(String dni) {
    assertThatIllegalArgumentException().isThrownBy(() -> VerificadorDni.digito(dni));
    assertThatIllegalArgumentException().isThrownBy(() -> VerificadorDni.letra(dni));
  }

  @ParameterizedTest
  @ValueSource(strings = {"42388604-3", "42388604-H", "42388604-h", "00000000-6", "00000000-K"})
  void aceptaUnDniConSuVerificador(String dniConVerificador) {
    assertThat(VerificadorDni.esValido(dniConVerificador)).isTrue();
  }

  @ParameterizedTest
  @NullSource
  @ValueSource(strings = {"", "42388604", "42388604-4", "42388604-A", "42388604-33", "4238860-3",
      "42388604 3", "4238860a-3", "42388604-?"})
  void rechazaUnVerificadorIncorrectoOUnFormatoQueNoEsDni(String texto) {
    assertThat(VerificadorDni.esValido(texto)).isFalse();
  }
}
