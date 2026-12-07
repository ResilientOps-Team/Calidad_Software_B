package pe.ated.padron.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatIllegalArgumentException;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.NullSource;
import org.junit.jupiter.params.provider.ValueSource;

class RegistroFuenteTest {

  private static RegistroFuente con(Fuente f, String codigo, String nombres, String paterno) {
    return new RegistroFuente(f, codigo, null, nombres, paterno, null, null, null, null, null, null);
  }

  @Test
  void copiaLosDatosYLasInconsistenciasParaSerInmutable() {
    Map<String, String> datos = new HashMap<>(Map.of("dni", "12345678"));
    Set<String> inconsistencias = new HashSet<>(Set.of("dni_sin_ceros"));

    var registro =
        new RegistroFuente(
            Fuente.MINSA, "MINSA-1", "12345678", "Ana", "Torres", null, null, null, null, datos,
            inconsistencias);
    datos.put("otro", "x");
    inconsistencias.add("otra");

    assertThat(registro.datos()).containsOnlyKeys("dni");
    assertThat(registro.inconsistencias()).containsExactly("dni_sin_ceros");
    assertThat(registro.tieneDni()).isTrue();
  }

  @Test
  void sinDatosNiInconsistenciasQuedanVacios() {
    var registro = con(Fuente.MINSA, "MINSA-1", "Ana", "Torres");

    assertThat(registro.datos()).isEmpty();
    assertThat(registro.inconsistencias()).isEmpty();
    assertThat(registro.tieneDni()).isFalse();
  }

  @Test
  void exigeFuente() {
    assertThatIllegalArgumentException().isThrownBy(() -> con(null, "MINSA-1", "Ana", "Torres"));
  }

  @ParameterizedTest
  @NullSource
  @ValueSource(strings = {"", "  "})
  void exigeCodigoDeOrigenNombresYApellidoPaterno(String vacio) {
    assertThatIllegalArgumentException().isThrownBy(() -> con(Fuente.MINSA, vacio, "Ana", "Torres"));
    assertThatIllegalArgumentException().isThrownBy(() -> con(Fuente.MINSA, "MINSA-1", vacio, "Torres"));
    assertThatIllegalArgumentException().isThrownBy(() -> con(Fuente.MINSA, "MINSA-1", "Ana", vacio));
  }
}
