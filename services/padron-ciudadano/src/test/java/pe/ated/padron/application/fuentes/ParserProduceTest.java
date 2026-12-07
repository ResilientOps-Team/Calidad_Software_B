package pe.ated.padron.application.fuentes;

import static org.assertj.core.api.Assertions.assertThat;
import static pe.ated.padron.application.fuentes.LectorDePrueba.CABECERA_PRODUCE;
import static pe.ated.padron.application.fuentes.LectorDePrueba.produce;

import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import pe.ated.padron.application.fuentes.ResultadoParseo.FilaRechazada;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Inconsistencia;
import pe.ated.padron.domain.RegistroFuente;

class ParserProduceTest {

  @Test
  void leeUnaFilaCompleta() {
    var resultado = produce("PRODUCE-0000001|DNI|95047344|CUSI|SOTO|HUGO|19770826|MASCULINO|150131|PESCA");

    assertThat(resultado.rechazadas()).isEmpty();
    RegistroFuente r = resultado.registros().get(0);
    assertThat(r.fuente()).isEqualTo(Fuente.PRODUCE);
    assertThat(r.codigoOrigen()).isEqualTo("PRODUCE-0000001");
    assertThat(r.dni()).isEqualTo("95047344");
    assertThat(r.nombres()).isEqualTo("HUGO");
    assertThat(r.apellidoPaterno()).isEqualTo("CUSI");
    assertThat(r.apellidoMaterno()).isEqualTo("SOTO");
    assertThat(r.fechaNacimiento()).isEqualTo(LocalDate.of(1977, 8, 26));
    assertThat(r.ubigeo()).isEqualTo("150131");
    assertThat(r.productor()).isNull();
    assertThat(r.inconsistencias()).isEmpty();
  }

  @ParameterizedTest(name = "ubigeo [{0}] → {1}")
  @CsvSource({"10101, 010101", "30101, 030101", "150101, 150101", "211101, 211101"})
  void elUbigeoGuardadoComoNumeroRecuperaSuCeroInicial(String crudo, String esperado) {
    var r =
        produce("PRODUCE-1|DNI|95047344|CUSI|SOTO|HUGO|19770826|MASCULINO|" + crudo + "|X")
            .registros()
            .get(0);

    assertThat(r.ubigeo()).isEqualTo(esperado);
    assertThat(r.inconsistencias()).isEmpty();
  }

  @Test
  void unUbigeoQueNoEstaEnElCatalogoSeDescarta() {
    var r = produce("PRODUCE-1|DNI|95047344|CUSI|SOTO|HUGO|19770826|MASCULINO|99999|X").registros().get(0);

    assertThat(r.ubigeo()).isNull();
    assertThat(r.inconsistencias()).containsExactly(Inconsistencia.UBIGEO_DESCONOCIDO);
  }

  @Test
  void soloUnDocumentoDeTipoDniEsUnDni() {
    var r =
        produce(
                "PRODUCE-1|CE|001234567|CUSI|SOTO|HUGO|19770826|MASCULINO|150131|X",
                "PRODUCE-2||95047344|CUSI|SOTO|HUGO|19770826|MASCULINO|150131|X",
                "PRODUCE-3|dni|95047344|CUSI|SOTO|HUGO|19770826|MASCULINO|150131|X")
            .registros();

    assertThat(r.get(0).dni()).isNull();
    assertThat(r.get(0).inconsistencias()).containsExactly(Inconsistencia.DOCUMENTO_NO_DNI);
    assertThat(r.get(1).dni()).isEqualTo("95047344");
    assertThat(r.get(2).dni()).isEqualTo("95047344");
  }

  @Test
  void separaLosApellidosQueVienenJuntosEnElPaterno() {
    var r =
        produce("PRODUCE-1|DNI|95047344|NUNEZ PEREZ||LOURDES|19890615|FEMENINO|110101|ACUICULTURA")
            .registros()
            .get(0);

    assertThat(r.apellidoPaterno()).isEqualTo("NUNEZ");
    assertThat(r.apellidoMaterno()).isEqualTo("PEREZ");
    assertThat(r.inconsistencias()).containsExactly(Inconsistencia.APELLIDOS_JUNTOS);
  }

  @Test
  void sinDniNiFechaLaFilaSigueSiendoValida() {
    var r = produce("PRODUCE-1|DNI||CUSI|SOTO|HUGO||MASCULINO|150131|X").registros().get(0);

    assertThat(r.dni()).isNull();
    assertThat(r.fechaNacimiento()).isNull();
    assertThat(r.inconsistencias())
        .containsExactlyInAnyOrder(Inconsistencia.DNI_FALTANTE, Inconsistencia.FECHA_FALTANTE);
  }

  @ParameterizedTest(name = "{0}")
  @CsvSource(
      delimiter = ';',
      value = {
        "PRODUCE-1|DNI|95047344|CUSI|SOTO||19770826|M|150131|X; falta el campo nombres",
        "PRODUCE-1|DNI|95047344||SOTO|HUGO|19770826|M|150131|X; falta el campo apellido paterno",
        "|DNI|95047344|CUSI|SOTO|HUGO|19770826|M|150131|X; falta el cod_administrado",
        "PRODUCE-1|DNI|9504734X|CUSI|SOTO|HUGO|19770826|M|150131|X; el DNI debe tener 8 dígitos",
        "PRODUCE-1|DNI|95047344|CUSI|SOTO|HUGO|19770230|M|150131|X; la fecha de nacimiento no es válida",
        "PRODUCE-1|DNI|95047344|CUSI|SOTO|HUGO|1977-08-26|M|150131|X; la fecha de nacimiento no es válida",
        "PRODUCE-1|DNI|95047344|CUSI|SOTO|HUGO|19770826|M|150131; la fila tiene 9 columnas y se esperaban 10",
      })
  void rechazaLaFilaInvalidaYExplicaPorQue(String fila, String detalle) {
    var resultado = produce(fila);

    assertThat(resultado.registros()).isEmpty();
    assertThat(resultado.rechazadas()).containsExactly(new FilaRechazada(2, detalle));
  }

  @Test
  void leeElArchivoEnIso88591ConTildesYEnies() {
    String csv =
        CABECERA_PRODUCE
            + "\nPRODUCE-1|DNI|95047344|NÚÑEZ|MUÑOZ|JOSÉ|19770826|MASCULINO|150131|MYPE METALMECÁNICA\n";

    var resultado =
        LectorDePrueba.LECTOR.leer(
            csv.getBytes(StandardCharsets.ISO_8859_1), Optional.of(Fuente.PRODUCE));

    RegistroFuente r = resultado.registros().get(0);
    assertThat(r.apellidoPaterno()).isEqualTo("NÚÑEZ");
    assertThat(r.apellidoMaterno()).isEqualTo("MUÑOZ");
    assertThat(r.nombres()).isEqualTo("JOSÉ");
    assertThat(r.datos()).containsEntry("actividad", "MYPE METALMECÁNICA");
  }
}
