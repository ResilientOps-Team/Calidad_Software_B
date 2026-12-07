package pe.ated.padron.application.fuentes;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.io.IOException;
import java.io.StringReader;
import org.junit.jupiter.api.Test;

class CatalogoUbigeoTest {

  private static final CatalogoUbigeo INEI = CatalogoUbigeo.cargar();

  @Test
  void cargaLos1874DistritosDelInei() {
    assertThat(INEI.tamano()).isEqualTo(1874);
  }

  @Test
  void validaLosCodigos() {
    assertThat(INEI.existe("150101")).isTrue();
    assertThat(INEI.existe("999999")).isFalse();
    assertThat(INEI.existe("15010")).isFalse();
    assertThat(INEI.existe(null)).isFalse();
  }

  @Test
  void traduceLosNombresAlCodigoSinImportarTildesNiMayusculas() {
    assertThat(INEI.codigo("Apurímac", "ABANCAY", "abancay")).contains("030101");
    assertThat(INEI.codigo("LIMA", "LIMA", "SAN ISIDRO")).contains("150131");
  }

  @Test
  void unDistritoInexistenteNoTieneCodigo() {
    assertThat(INEI.codigo("LIMA", "LIMA", "MACONDO")).isEmpty();
    assertThat(INEI.codigo(null, null, null)).isEmpty();
  }

  @Test
  void dicenQueDepartamentoEsUnUbigeo() {
    assertThat(INEI.departamento("211101")).contains("PUNO");
    assertThat(INEI.departamento("030101")).contains("APURIMAC");
    assertThat(INEI.departamento("000000")).isEmpty();
  }

  @Test
  void unCatalogoConUnCodigoMalFormadoNoSeCarga() {
    String csv = "ubigeo,departamento,provincia,distrito\n15010,LIMA,LIMA,LIMA\n";

    assertThatThrownBy(() -> new CatalogoUbigeo(new StringReader(csv)))
        .isInstanceOf(IllegalStateException.class)
        .hasMessageContaining("fila 1");
  }

  @Test
  void unCatalogoPequenoSeLeeDeCualquierReader() throws IOException {
    String csv = "ubigeo,departamento,provincia,distrito\n010101,AMAZONAS,CHACHAPOYAS,CHACHAPOYAS\n";

    var catalogo = new CatalogoUbigeo(new StringReader(csv));

    assertThat(catalogo.tamano()).isEqualTo(1);
    assertThat(catalogo.codigo("amazonas", "chachapoyas", "chachapoyas")).contains("010101");
  }
}
