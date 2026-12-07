package pe.ated.padron.domain;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

class ClavesTest {

  @ParameterizedTest
  @CsvSource({"Maíz,maiz", "MAIZ,maiz", "maiz,maiz", "  Café   Pergamino ,cafe pergamino", "Ñame,name"})
  void elCultivoSeCompararSinTildesNiMayusculas(String texto, String esperado) {
    assertThat(Claves.cultivo(texto)).isEqualTo(esperado);
  }

  @ParameterizedTest
  @CsvSource({"Apurímac,APURIMAC", "puno,PUNO", "San Martín,SAN MARTIN", "LA   LIBERTAD,LA LIBERTAD"})
  void laRegionSeCompararEnMayusculasSinTildes(String texto, String esperada) {
    assertThat(Claves.region(texto)).isEqualTo(esperada);
  }

  @Test
  void sinTextoLaClaveEstaVacia() {
    assertThat(Claves.cultivo(null)).isEmpty();
    assertThat(Claves.region("   ")).isEmpty();
  }

  @Test
  void unaListaDeRegionesSeSeparaPorComasYSeNormaliza() {
    assertThat(Claves.regiones("puno, Cusco ,,APURÍMAC,puno"))
        .isEqualTo(List.of("PUNO", "CUSCO", "APURIMAC"));
  }

  @Test
  void sinListaNoHayRegiones() {
    assertThat(Claves.regiones(null)).isEmpty();
    assertThat(Claves.regiones(" , ")).isEmpty();
  }
}
