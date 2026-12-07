package pe.ated.padron.application.fuentes;

import static org.assertj.core.api.Assertions.assertThat;

import java.nio.charset.StandardCharsets;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.NullAndEmptySource;
import org.junit.jupiter.params.provider.ValueSource;

class TextoCsvTest {

  @Test
  void decodificaUtf8() {
    byte[] bytes = "Núñez;Ñahui".getBytes(StandardCharsets.UTF_8);

    assertThat(TextoCsv.decodificar(bytes)).isEqualTo("Núñez;Ñahui");
  }

  @Test
  void quitaElBomDeUtf8() {
    byte[] contenido = "CODIGO;APELLIDOS".getBytes(StandardCharsets.UTF_8);
    byte[] conBom = new byte[contenido.length + 3];
    conBom[0] = (byte) 0xEF;
    conBom[1] = (byte) 0xBB;
    conBom[2] = (byte) 0xBF;
    System.arraycopy(contenido, 0, conBom, 3, contenido.length);

    assertThat(TextoCsv.decodificar(conBom)).isEqualTo("CODIGO;APELLIDOS");
  }

  @Test
  void siNoEsUtf8ValidoLoTomaComoIso88591() {
    byte[] latin1 = "MYPE METALMECÁNICA|NÚÑEZ".getBytes(StandardCharsets.ISO_8859_1);

    assertThat(TextoCsv.decodificar(latin1)).isEqualTo("MYPE METALMECÁNICA|NÚÑEZ");
  }

  @Test
  void unArchivoVacioSeDecodificaVacio() {
    assertThat(TextoCsv.decodificar(new byte[0])).isEmpty();
  }

  @ParameterizedTest(name = "[{0}] → [{1}]")
  @CsvSource(
      delimiter = '|',
      value = {
        "  Ana   María | Ana María",
        "Ana | Ana",
        "'José Luis' | José Luis",
        "' \t Soto Gomez ' | Soto Gomez",
      })
  void limpiaLosEspacios(String crudo, String esperado) {
    assertThat(TextoCsv.limpiar(crudo)).isEqualTo(esperado);
  }

  @ParameterizedTest
  @NullAndEmptySource
  @ValueSource(strings = {"   ", "\t", " "})
  void unTextoSinContenidoQuedaNulo(String crudo) {
    assertThat(TextoCsv.limpiar(crudo)).isNull();
    assertThat(TextoCsv.tieneEspaciosExtra(crudo)).isFalse();
  }

  @ParameterizedTest
  @ValueSource(strings = {" Ana", "Ana ", "Ana  María", " Ana María "})
  void detectaLosEspaciosExtra(String crudo) {
    assertThat(TextoCsv.tieneEspaciosExtra(crudo)).isTrue();
  }

  @ParameterizedTest
  @ValueSource(strings = {"Ana", "Ana María"})
  void unTextoLimpioNoTieneEspaciosExtra(String crudo) {
    assertThat(TextoCsv.tieneEspaciosExtra(crudo)).isFalse();
  }

  @ParameterizedTest(name = "[{0}] → [{1}]")
  @CsvSource(
      delimiter = '|',
      value = {
        "Apurímac | APURIMAC",
        "  HUÁNUCO  | HUANUCO",
        "ÑUÑOA | NUNOA",
        "San  Martín | SAN MARTIN",
        "'' | ''",
      })
  void laClaveDeUnLugarNoDependeDeTildesNiMayusculas(String texto, String esperada) {
    assertThat(TextoCsv.claveDeLugar(texto)).isEqualTo(esperada);
  }

  @Test
  void laClaveDeUnLugarSinTextoEsVacia() {
    assertThat(TextoCsv.claveDeLugar(null)).isEmpty();
    assertThat(TextoCsv.claveDeLugar("   ")).isEmpty();
  }

  @ParameterizedTest(name = "[{0}] → [{1}]")
  @CsvSource(
      delimiter = '|',
      value = {
        "NRO_DOCUMENTO | nro_documento",
        "Fecha Nacimiento | fecha_nacimiento",
        " FEC_NACIMIENTO | fec_nacimiento",
        "Código | codigo",
      })
  void laClaveDeUnaColumnaNoDependeDeMayusculasNiTildes(String nombre, String esperada) {
    assertThat(TextoCsv.claveDeColumna(nombre)).isEqualTo(esperada);
  }

  @Test
  void laClaveDeUnaColumnaSinNombreEsVacia() {
    assertThat(TextoCsv.claveDeColumna(null)).isEmpty();
    assertThat(TextoCsv.claveDeColumna("  ")).isEmpty();
  }
}
