package pe.ated.padron.application.fuentes;

import static org.assertj.core.api.Assertions.assertThat;
import static pe.ated.padron.application.fuentes.LectorDePrueba.minsa;

import java.time.LocalDate;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import pe.ated.padron.application.fuentes.ResultadoParseo.FilaRechazada;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Inconsistencia;
import pe.ated.padron.domain.RegistroFuente;

class ParserMinsaTest {

  @Test
  void leeUnaFilaCompletaSinInconsistencias() {
    var resultado = minsa("MINSA-0000001,12345678,José Luis,Núñez,Quispe,1985-03-14,M,150101");

    assertThat(resultado.rechazadas()).isEmpty();
    assertThat(resultado.registros()).hasSize(1);
    RegistroFuente r = resultado.registros().get(0);
    assertThat(r.fuente()).isEqualTo(Fuente.MINSA);
    assertThat(r.codigoOrigen()).isEqualTo("MINSA-0000001");
    assertThat(r.dni()).isEqualTo("12345678");
    assertThat(r.nombres()).isEqualTo("José Luis");
    assertThat(r.apellidoPaterno()).isEqualTo("Núñez");
    assertThat(r.apellidoMaterno()).isEqualTo("Quispe");
    assertThat(r.fechaNacimiento()).isEqualTo(LocalDate.of(1985, 3, 14));
    assertThat(r.ubigeo()).isEqualTo("150101");
    assertThat(r.productor()).isNull();
    assertThat(r.inconsistencias()).isEmpty();
  }

  @Test
  void guardaLaFilaTalComoVinoParaElLinaje() {
    var r = minsa("MINSA-1,12345678,José Luis,Núñez,Quispe,1985-03-14,M,150101").registros().get(0);

    assertThat(r.datos())
        .containsEntry("id_registro", "MINSA-1")
        .containsEntry("dni", "12345678")
        .containsEntry("sexo", "M")
        .containsEntry("ubigeo_domicilio", "150101")
        .hasSize(8);
  }

  @Test
  void anotaLasInconsistenciasSinRechazarLaFila() {
    var resultado =
        minsa(
            "MINSA-1,1340220,Ana,Rojas,Vilca,1975-11-15,F,090101",
            "MINSA-2,,Ana,Rojas,Vilca,1975-11-15,F,090101",
            "MINSA-3,12345678,Ana,Rojas,,1975-11-15,F,090101",
            "MINSA-4,12345678,Ana,Soto Gomez,,1975-11-15,F,090101",
            "MINSA-5,12345678,Ana,Rojas,Vilca,,F,090101",
            "MINSA-6,12345678,\"  Ana   María \",Rojas,Vilca,1975-11-15,F,090101",
            "MINSA-7,12345678,Ana,Rojas,Vilca,1975-11-15,F,999999",
            "MINSA-8,12345678,Ana,Rojas,Vilca,1975-11-15,F,");

    assertThat(resultado.rechazadas()).isEmpty();
    var r = resultado.registros();
    assertThat(r.get(0).dni()).isEqualTo("01340220");
    assertThat(r.get(0).inconsistencias()).containsExactly(Inconsistencia.DNI_SIN_CEROS);
    assertThat(r.get(1).dni()).isNull();
    assertThat(r.get(1).inconsistencias()).containsExactly(Inconsistencia.DNI_FALTANTE);
    assertThat(r.get(2).apellidoMaterno()).isNull();
    assertThat(r.get(2).inconsistencias()).containsExactly(Inconsistencia.APELLIDO_MATERNO_FALTANTE);
    assertThat(r.get(3).apellidoPaterno()).isEqualTo("Soto");
    assertThat(r.get(3).apellidoMaterno()).isEqualTo("Gomez");
    assertThat(r.get(3).inconsistencias()).containsExactly(Inconsistencia.APELLIDOS_JUNTOS);
    assertThat(r.get(4).fechaNacimiento()).isNull();
    assertThat(r.get(4).inconsistencias()).containsExactly(Inconsistencia.FECHA_FALTANTE);
    assertThat(r.get(5).nombres()).isEqualTo("Ana María");
    assertThat(r.get(5).inconsistencias()).containsExactly(Inconsistencia.ESPACIOS_EXTRA);
    assertThat(r.get(6).ubigeo()).isNull();
    assertThat(r.get(6).inconsistencias()).containsExactly(Inconsistencia.UBIGEO_DESCONOCIDO);
    assertThat(r.get(7).ubigeo()).isNull();
    assertThat(r.get(7).inconsistencias()).containsExactly(Inconsistencia.UBIGEO_FALTANTE);
  }

  @ParameterizedTest(name = "{0}")
  @CsvSource(
      delimiter = '|',
      value = {
        "MINSA-1,12345678,,Rojas,Vilca,1975-11-15,F,090101 | falta el campo nombres",
        "MINSA-1,12345678,Ana,,Vilca,1975-11-15,F,090101 | falta el campo apellido paterno",
        "MINSA-1,12345678,Ana,   ,Vilca,1975-11-15,F,090101 | falta el campo apellido paterno",
        ",12345678,Ana,Rojas,Vilca,1975-11-15,F,090101 | falta el id_registro",
        "MINSA-1,1234567X,Ana,Rojas,Vilca,1975-11-15,F,090101 | el DNI debe tener 8 dígitos",
        "MINSA-1,00000000,Ana,Rojas,Vilca,1975-11-15,F,090101 | el DNI 00000000 no es válido",
        "MINSA-1,42388604-4,Ana,Rojas,Vilca,1975-11-15,F,090101 | el dígito verificador del DNI no coincide",
        "MINSA-1,12345678,Ana,Rojas,Vilca,1975-02-30,F,090101 | la fecha de nacimiento no es válida",
        "MINSA-1,12345678,Ana,Rojas,Vilca,15/11/1975,F,090101 | la fecha de nacimiento no es válida",
        "MINSA-1,12345678,Ana,Rojas,Vilca,1899-12-31,F,090101 | la fecha de nacimiento no es creíble",
        "MINSA-1,12345678,Ana,Rojas,Vilca,2026-12-07,F,090101 | la fecha de nacimiento no es creíble",
        "MINSA-1,12345678,Ana,Rojas,Vilca,1975-11-15,F | la fila tiene 7 columnas y se esperaban 8",
        "MINSA-1,12345678,Ana,Rojas,Vilca,1975-11-15,F,090101,extra | la fila tiene 9 columnas y se esperaban 8",
      })
  void rechazaLaFilaInvalidaYExplicaPorQue(String fila, String detalle) {
    var resultado = minsa(fila);

    assertThat(resultado.registros()).isEmpty();
    assertThat(resultado.rechazadas()).containsExactly(new FilaRechazada(2, detalle));
  }

  @Test
  void unNombreDeMasDeCienCaracteresSeRechazaPorqueElMotorNoLoAcepta() {
    String largo = "A".repeat(101);

    var resultado = minsa("MINSA-1,12345678," + largo + ",Rojas,Vilca,1975-11-15,F,090101");

    assertThat(resultado.rechazadas())
        .containsExactly(new FilaRechazada(2, "el campo nombres tiene más de 100 caracteres"));
  }

  @Test
  void unaFilaInvalidaNoDetieneLasDemasYSuNumeroEsElDelArchivo() {
    var resultado =
        minsa(
            "MINSA-1,12345678,Ana,Rojas,Vilca,1975-11-15,F,090101",
            "MINSA-2,1234567X,Luis,Mendoza,Rojas,1982-09-09,M,150101",
            "MINSA-3,87654321,Rosa,Flores,Ccahuana,1990-07-02,F,211101");

    assertThat(resultado.registros()).extracting(RegistroFuente::codigoOrigen)
        .containsExactly("MINSA-1", "MINSA-3");
    assertThat(resultado.rechazadas()).extracting(FilaRechazada::fila).containsExactly(3);
    assertThat(resultado.filasLeidas()).isEqualTo(3);
  }

  @Test
  void elMensajeDeUnaFilaRechazadaNoIncluyeDatosPersonales() {
    var resultado = minsa("MINSA-1,1234567X,Ana,Rojas,Vilca,1975-02-30,F,090101");

    assertThat(resultado.rechazadas().get(0).detalle()).doesNotContain("1234567X", "1975");
  }

  @Test
  void aceptaElDniConSuDigitoVerificador() {
    var resultado = minsa("MINSA-1,42388604-3,Ana,Rojas,Vilca,1975-11-15,F,090101");

    assertThat(resultado.registros().get(0).dni()).isEqualTo("42388604");
  }
}
