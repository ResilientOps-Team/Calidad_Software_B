package pe.ated.padron.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatIllegalArgumentException;

import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;

class SeparadorApellidosTest {

  @ParameterizedTest(name = "{0} → [{1}] [{2}]")
  @CsvSource(
      value = {
        "NUÑEZ PEREZ; NUÑEZ; PEREZ",
        "Soto Gomez; Soto; Gomez",
        "ROJAS DEL CASTILLO; ROJAS; DEL CASTILLO",
        "DE LA CRUZ GARCIA; DE LA CRUZ; GARCIA",
        "DE LA CRUZ DE LA TORRE; DE LA CRUZ; DE LA TORRE",
        "SAN MARTIN FLORES; SAN MARTIN; FLORES",
        "RUIZ Y PAVON; RUIZ; Y PAVON",
        "  QUISPE    MAMANI  ; QUISPE; MAMANI",
        "SOTO GOMEZ PEREZ; SOTO; GOMEZ PEREZ",
        "Díaz de la Vega; Díaz; de la Vega",
      },
      delimiter = ';')
  void separaPaternoYMaterno(String texto, String paterno, String materno) {
    var apellidos = SeparadorApellidos.separar(texto);

    assertThat(apellidos.paterno()).isEqualTo(paterno);
    assertThat(apellidos.materno()).isEqualTo(materno);
  }

  @ParameterizedTest
  @ValueSource(strings = {"NUÑEZ\tPEREZ", "NUÑEZ PEREZ", "NUÑEZ PEREZ"})
  void separaPorCualquierTipoDeEspacio(String texto) {
    var apellidos = SeparadorApellidos.separar(texto);

    assertThat(apellidos.paterno()).isEqualTo("NUÑEZ");
    assertThat(apellidos.materno()).isEqualTo("PEREZ");
  }

  @ParameterizedTest
  @ValueSource(strings = {"QUISPE", "DE LA CRUZ", "  Mamani ", "SAN MARTIN"})
  void conUnSoloApellidoNoHayMaterno(String texto) {
    var apellidos = SeparadorApellidos.separar(texto);

    assertThat(apellidos.paterno()).isEqualTo(texto.strip());
    assertThat(apellidos.materno()).isNull();
  }

  @ParameterizedTest
  @CsvSource(
      value = {"ROJAS DE; ROJAS DE; ", "ROJAS DE LA; ROJAS DE LA; "},
      delimiter = ';')
  void unaParticulaAlFinalSeQuedaConLaPalabraAnterior(String texto, String paterno) {
    var apellidos = SeparadorApellidos.separar(texto);

    assertThat(apellidos.paterno()).isEqualTo(paterno);
    assertThat(apellidos.materno()).isNull();
  }

  @ParameterizedTest
  @CsvSource(
      value = {"QUISPE, 1", "NUÑEZ PEREZ, 2", "DE LA CRUZ GARCIA, 2", "A B C, 3"})
  void cuentaLosApellidos(String texto, int cantidad) {
    assertThat(SeparadorApellidos.contar(texto)).isEqualTo(cantidad);
  }

  @ParameterizedTest
  @ValueSource(strings = {"", "   "})
  void noSePuedeSepararUnTextoVacio(String texto) {
    assertThatIllegalArgumentException().isThrownBy(() -> SeparadorApellidos.separar(texto));
  }
}
