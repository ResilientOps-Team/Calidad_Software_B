package pe.ated.padron.application.fuentes;

import static org.assertj.core.api.Assertions.assertThat;
import static pe.ated.padron.application.fuentes.LectorDePrueba.CABECERA_MINAGRI;
import static pe.ated.padron.application.fuentes.LectorDePrueba.minagri;

import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import pe.ated.padron.application.fuentes.ResultadoParseo.FilaRechazada;
import pe.ated.padron.domain.DatosProductor;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Inconsistencia;
import pe.ated.padron.domain.RegistroFuente;

class ParserMinagriTest {

  private static final String CELIA =
      "MINAGRI-0000001;01028718;CHAVEZ MEDINA;CELIA;23/09/2004;APURÍMAC;ABANCAY;ABANCAY;PALTA;"
          + "3,76;922952744;celia.chavez.163@ated.test";

  @Test
  void leeUnaFilaCompletaConSusDatosDeProductor() {
    var resultado = minagri(CELIA);

    assertThat(resultado.rechazadas()).isEmpty();
    RegistroFuente r = resultado.registros().get(0);
    assertThat(r.fuente()).isEqualTo(Fuente.MINAGRI);
    assertThat(r.codigoOrigen()).isEqualTo("MINAGRI-0000001");
    assertThat(r.dni()).isEqualTo("01028718");
    assertThat(r.nombres()).isEqualTo("CELIA");
    assertThat(r.apellidoPaterno()).isEqualTo("CHAVEZ");
    assertThat(r.apellidoMaterno()).isEqualTo("MEDINA");
    assertThat(r.fechaNacimiento()).isEqualTo(LocalDate.of(2004, 9, 23));
    assertThat(r.ubigeo()).isEqualTo("030101");
    assertThat(r.productor())
        .isEqualTo(
            new DatosProductor(
                "palta",
                "APURIMAC",
                new BigDecimal("3.76"),
                "922952744",
                "celia.chavez.163@ated.test"));
    assertThat(r.inconsistencias()).isEmpty();
  }

  @Test
  void separaLosApellidosJuntosRespetandoLasParticulas() {
    var r =
        minagri(
                "MINAGRI-1;12345678;ROJAS DEL CASTILLO;CÉSAR WILBER;20/04/1955;MOQUEGUA;"
                    + "MARISCAL NIETO;MOQUEGUA;QUINUA;4,15;955792377;cesar@ated.test",
                "MINAGRI-2;12345679;DE LA CRUZ GARCIA;ANA;20/04/1955;LIMA;LIMA;LIMA;PAPA;1;;")
            .registros();

    assertThat(r.get(0).apellidoPaterno()).isEqualTo("ROJAS");
    assertThat(r.get(0).apellidoMaterno()).isEqualTo("DEL CASTILLO");
    assertThat(r.get(0).nombres()).isEqualTo("CÉSAR WILBER");
    assertThat(r.get(0).inconsistencias()).doesNotContain(Inconsistencia.APELLIDOS_JUNTOS);
    assertThat(r.get(1).apellidoPaterno()).isEqualTo("DE LA CRUZ");
    assertThat(r.get(1).apellidoMaterno()).isEqualTo("GARCIA");
  }

  @Test
  void unSoloApellidoDejaElMaternoVacioYLoAnota() {
    var r =
        minagri("MINAGRI-1;12345678;QUISPE;ANA;20/04/1955;LIMA;LIMA;LIMA;PAPA;1;;").registros().get(0);

    assertThat(r.apellidoPaterno()).isEqualTo("QUISPE");
    assertThat(r.apellidoMaterno()).isNull();
    assertThat(r.inconsistencias()).contains(Inconsistencia.APELLIDO_MATERNO_FALTANTE);
  }

  @Test
  void rellenaElDniAlQueSeLeCayeronLosCerosYLoAnota() {
    var r = minagri(CELIA.replace("01028718", "1028718")).registros().get(0);

    assertThat(r.dni()).isEqualTo("01028718");
    assertThat(r.inconsistencias()).containsExactly(Inconsistencia.DNI_SIN_CEROS);
  }

  @Test
  void laRegionEsElDepartamentoTalComoLoEscribeElIneiParaQueCoincidaEntreFuentes() {
    var r = minagri(CELIA.replace("APURÍMAC", "Apurímac")).registros().get(0);

    assertThat(r.productor().departamento()).isEqualTo("APURIMAC");
  }

  @Test
  void unDistritoQueNoExisteDejaElUbigeoVacioPeroConservaLaRegionDeLaFila() {
    var r = minagri(CELIA.replace("ABANCAY;ABANCAY;PALTA", "ABANCAY;MACONDO;PALTA")).registros().get(0);

    assertThat(r.ubigeo()).isNull();
    assertThat(r.inconsistencias()).containsExactly(Inconsistencia.UBIGEO_DESCONOCIDO);
    assertThat(r.productor().departamento()).isEqualTo("APURIMAC");
  }

  @Test
  void sinCultivoNoHayProductor() {
    var r = minagri(CELIA.replace("PALTA", "")).registros().get(0);

    assertThat(r.productor()).isNull();
    assertThat(r.inconsistencias()).containsExactly(Inconsistencia.PRODUCTOR_INCOMPLETO);
  }

  @Test
  void sinDepartamentoNiUbigeoNoHayProductor() {
    var r = minagri("MINAGRI-1;12345678;QUISPE MAMANI;ANA;20/04/1955;;;;PAPA;1;;").registros().get(0);

    assertThat(r.productor()).isNull();
    assertThat(r.inconsistencias())
        .contains(Inconsistencia.UBIGEO_FALTANTE, Inconsistencia.PRODUCTOR_INCOMPLETO);
  }

  @ParameterizedTest(name = "hectáreas [{0}] → {1}")
  @CsvSource(
      delimiter = '|',
      value = {"3,76|3.76", "3.76|3.76", "0|0", "2,50|2.50", "999999,99|999999.99"})
  void aceptaHectareasConComaOPuntoDecimal(String crudo, BigDecimal esperado) {
    var r = minagri(CELIA.replace("3,76", crudo)).registros().get(0);

    assertThat(r.productor().hectareas()).isEqualByComparingTo(esperado);
    assertThat(r.inconsistencias()).isEmpty();
  }

  @ParameterizedTest(name = "hectáreas [{0}] es inválido")
  @CsvSource(delimiter = '|', value = {"abc", "-1", "1000000", "1,2,3", "NaN"})
  void unaSuperficieInvalidaSeDescartaYSeAnota(String crudo) {
    var r = minagri(CELIA.replace("3,76", crudo)).registros().get(0);

    assertThat(r.productor().hectareas()).isNull();
    assertThat(r.inconsistencias()).containsExactly(Inconsistencia.HECTAREAS_INVALIDAS);
  }

  @Test
  void sinHectareasNoEsUnaInconsistencia() {
    var r = minagri(CELIA.replace("3,76", "")).registros().get(0);

    assertThat(r.productor().hectareas()).isNull();
    assertThat(r.inconsistencias()).isEmpty();
  }

  @ParameterizedTest(name = "celular [{0}]")
  @CsvSource(value = {"12345", "822952744", "92295274", "9229527444", "abcdefghi"})
  void unCelularQueNoTieneNueveDigitosQueEmpiezanEn9SeDescarta(String crudo) {
    var r = minagri(CELIA.replace("922952744", crudo)).registros().get(0);

    assertThat(r.productor().celular()).isNull();
    assertThat(r.inconsistencias()).containsExactly(Inconsistencia.CELULAR_INVALIDO);
  }

  @ParameterizedTest(name = "correo [{0}]")
  @CsvSource(value = {"no-es-correo", "a@", "@b.pe", "a b@c.pe", "a@@b.pe"})
  void unCorreoInvalidoSeDescartaYSeAnota(String crudo) {
    var r = minagri(CELIA.replace("celia.chavez.163@ated.test", crudo)).registros().get(0);

    assertThat(r.productor().correo()).isNull();
    assertThat(r.inconsistencias()).containsExactly(Inconsistencia.CORREO_INVALIDO);
  }

  @Test
  void elCorreoSeGuardaEnMinusculas() {
    var r = minagri(CELIA.replace("celia.chavez.163@ated.test", "Celia.Chavez@ATED.test")).registros().get(0);

    assertThat(r.productor().correo()).isEqualTo("celia.chavez@ated.test");
  }

  @Test
  void sinCelularNiCorreoElProductorSigueExistiendo() {
    var r =
        minagri(CELIA.replace("922952744", "").replace("celia.chavez.163@ated.test", ""))
            .registros()
            .get(0);

    assertThat(r.productor().celular()).isNull();
    assertThat(r.productor().correo()).isNull();
    assertThat(r.inconsistencias()).isEmpty();
  }

  @ParameterizedTest(name = "{0}")
  @CsvSource(
      delimiter = '|',
      value = {
        "MINAGRI-1;12345678;;ANA;20/04/1955;LIMA;LIMA;LIMA;PAPA;1;; | falta el campo apellidos",
        "MINAGRI-1;12345678;QUISPE MAMANI;;20/04/1955;LIMA;LIMA;LIMA;PAPA;1;; | falta el campo nombres",
        ";12345678;QUISPE MAMANI;ANA;20/04/1955;LIMA;LIMA;LIMA;PAPA;1;; | falta el CODIGO",
        "MINAGRI-1;1234567X;QUISPE MAMANI;ANA;20/04/1955;LIMA;LIMA;LIMA;PAPA;1;; | el DNI debe tener 8 dígitos",
        "MINAGRI-1;12345678;QUISPE MAMANI;ANA;31/02/1990;LIMA;LIMA;LIMA;PAPA;1;; | la fecha de nacimiento no es válida",
        "MINAGRI-1;12345678;QUISPE MAMANI;ANA;1990-02-01;LIMA;LIMA;LIMA;PAPA;1;; | la fecha de nacimiento no es válida",
        "MINAGRI-1;12345678;QUISPE MAMANI;ANA;20/04/1955;LIMA;LIMA;LIMA;PAPA;1 | la fila tiene 10 columnas y se esperaban 12",
      })
  void rechazaLaFilaInvalidaYExplicaPorQue(String fila, String detalle) {
    var resultado = minagri(fila);

    assertThat(resultado.registros()).isEmpty();
    assertThat(resultado.rechazadas()).containsExactly(new FilaRechazada(2, detalle));
  }

  @Test
  void leeElArchivoConBomYFinDeLineaCrlfComoLoExportaExcel() {
    String csv = (CABECERA_MINAGRI + "\n" + CELIA + "\n").replace("\n", "\r\n");
    byte[] contenido = ("﻿" + csv).getBytes(StandardCharsets.UTF_8);

    var resultado = LectorDePrueba.LECTOR.leer(contenido, Optional.of(Fuente.MINAGRI));

    assertThat(resultado.rechazadas()).isEmpty();
    assertThat(resultado.registros()).hasSize(1);
    assertThat(resultado.registros().get(0).datos()).containsEntry("CODIGO", "MINAGRI-0000001");
  }

  @Test
  void elLinajeConservaLosNombresDeColumnaOriginalesYElDecimalConComa() {
    var r = minagri(CELIA).registros().get(0);

    assertThat(r.datos())
        .containsEntry("NRO_DOCUMENTO", "01028718")
        .containsEntry("APELLIDOS", "CHAVEZ MEDINA")
        .containsEntry("DEPARTAMENTO", "APURÍMAC")
        .containsEntry("HECTAREAS", "3,76")
        .hasSize(12);
  }
}
