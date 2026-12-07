package pe.ated.padron.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatIllegalArgumentException;

import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class CiudadanoTest {

  private static final UUID ID = UUID.fromString("6f1c2a52-4f0e-4a37-9d7e-0b1e7a3f9c11");

  private static RegistroFuente registro(
      Fuente fuente, String codigo, String dni, String nombres, String materno, String ubigeo) {
    return new RegistroFuente(
        fuente, codigo, dni, nombres, "Núñez", materno, Ejemplos.NACIMIENTO, ubigeo, null,
        Map.of(), Set.of());
  }

  @Test
  void laPersonaTomaElDatoDeLaFuenteMasConfiableYCompletaLoQueFalta() {
    var minagri = registro(Fuente.MINAGRI, "MINAGRI-1", null, "JOSE", "QUISPE", "150101");
    var minsa = registro(Fuente.MINSA, "MINSA-1", "12345678", "José", null, null);

    var ciudadano = Ciudadano.nuevo(ID, List.of(minagri, minsa));

    assertThat(ciudadano.id()).isEqualTo(ID);
    assertThat(ciudadano.dni()).isEqualTo("12345678");
    assertThat(ciudadano.nombres()).isEqualTo("José");
    assertThat(ciudadano.apellidoMaterno()).isEqualTo("QUISPE");
    assertThat(ciudadano.ubigeo()).isEqualTo("150101");
    assertThat(ciudadano.fechaNacimiento()).isEqualTo(Ejemplos.NACIMIENTO);
  }

  @Test
  void ganaElNombreMasCompletoAunqueVengaDeUnaFuenteMenosConfiable() {
    var minsa = registro(Fuente.MINSA, "MINSA-1", null, "José", null, null);
    var minagri = registro(Fuente.MINAGRI, "MINAGRI-1", null, "JOSE LUIS", null, null);

    assertThat(Ciudadano.nuevo(ID, List.of(minsa, minagri)).nombres()).isEqualTo("JOSE LUIS");
  }

  @Test
  void cuentaLasPalabrasAunqueLasSepareUnaTabulacionOUnEspacioDeNoSeparacion() {
    var minsa = registro(Fuente.MINSA, "MINSA-1", null, "José", null, null);
    var minagri = registro(Fuente.MINAGRI, "MINAGRI-1", null, "JOSE\tLUIS", null, null);
    var produce = registro(Fuente.PRODUCE, "PRODUCE-1", null, "JOSE LUIS", null, null);

    assertThat(Ciudadano.nuevo(ID, List.of(minsa, minagri)).nombres()).isEqualTo("JOSE\tLUIS");
    assertThat(Ciudadano.nuevo(ID, List.of(minsa, produce)).nombres()).isEqualTo("JOSE LUIS");
  }

  @Test
  void enUnEmpateDeNombresGanaLaFuenteMasConfiable() {
    var minagri = registro(Fuente.MINAGRI, "MINAGRI-1", null, "JOSE LUIS", null, null);
    var produce = registro(Fuente.PRODUCE, "PRODUCE-1", null, "JOSE LUIS", null, null);
    var minsa = registro(Fuente.MINSA, "MINSA-1", null, "José Luis", null, null);

    assertThat(Ciudadano.nuevo(ID, List.of(minagri, produce, minsa)).nombres()).isEqualTo("José Luis");
  }

  @Test
  void unaPersonaNecesitaAlMenosUnRegistro() {
    assertThatIllegalArgumentException().isThrownBy(() -> Ciudadano.nuevo(ID, List.of()));
  }

  @Test
  void completarConAgregaLoQueFaltaYNoCambiaLoQueYaTiene() {
    var actual = new Ciudadano(ID, null, "Ana", "Torres", null, null, null);
    var nuevo = registro(Fuente.MINAGRI, "MINAGRI-1", "87654321", "ANA MARIA", "VEGA", "040101");

    var completado = actual.completarCon(List.of(nuevo));

    assertThat(completado.nombres()).isEqualTo("Ana");
    assertThat(completado.dni()).isEqualTo("87654321");
    assertThat(completado.apellidoMaterno()).isEqualTo("VEGA");
    assertThat(completado.fechaNacimiento()).isEqualTo(Ejemplos.NACIMIENTO);
    assertThat(completado.ubigeo()).isEqualTo("040101");
  }

  @Test
  void completarConNoSobrescribeLosDatosExistentes() {
    var actual =
        new Ciudadano(ID, "11111111", "Ana", "Torres", "Vega", LocalDate.of(1990, 1, 1), "010101");
    var nuevo = registro(Fuente.MINSA, "MINSA-1", "22222222", "Anita", "Rojas", "150101");

    assertThat(actual.completarCon(List.of(nuevo))).isEqualTo(actual);
  }

  @Test
  void exigeIdNombresYApellidoPaterno() {
    assertThatIllegalArgumentException()
        .isThrownBy(() -> new Ciudadano(null, null, "Ana", "Torres", null, null, null));
    assertThatIllegalArgumentException()
        .isThrownBy(() -> new Ciudadano(ID, null, " ", "Torres", null, null, null));
    assertThatIllegalArgumentException()
        .isThrownBy(() -> new Ciudadano(ID, null, "Ana", null, null, null, null));
    assertThatIllegalArgumentException()
        .isThrownBy(() -> new Ciudadano(ID, null, "Ana", " ", null, null, null));
    assertThatIllegalArgumentException()
        .isThrownBy(() -> new Ciudadano(ID, null, null, "Torres", null, null, null));
  }
}
