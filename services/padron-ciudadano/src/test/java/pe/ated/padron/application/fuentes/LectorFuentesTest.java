package pe.ated.padron.application.fuentes;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static pe.ated.padron.application.fuentes.LectorDePrueba.CABECERA_MINAGRI;
import static pe.ated.padron.application.fuentes.LectorDePrueba.CABECERA_MINSA;
import static pe.ated.padron.application.fuentes.LectorDePrueba.CABECERA_PRODUCE;
import static pe.ated.padron.application.fuentes.LectorDePrueba.LECTOR;

import java.nio.charset.StandardCharsets;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;
import pe.ated.padron.domain.Fuente;

class LectorFuentesTest {

  private static byte[] bytes(String texto) {
    return texto.getBytes(StandardCharsets.UTF_8);
  }

  // ---- Detección de la fuente por las columnas ----

  @ParameterizedTest(name = "{0}")
  @CsvSource(
      delimiter = '#',
      value = {
        "MINSA# id_registro,dni,nombres,apellido_paterno,apellido_materno,fecha_nacimiento,sexo,ubigeo_domicilio",
        "MINAGRI# CODIGO;NRO_DOCUMENTO;APELLIDOS;NOMBRES;FEC_NACIMIENTO;DEPARTAMENTO;PROVINCIA;DISTRITO;CULTIVO;HECTAREAS;CELULAR;CORREO",
        "PRODUCE# cod_administrado|tipo_documento|num_documento|ape_paterno|ape_materno|nombres|fec_nac|sexo|cod_ubigeo|actividad",
      })
  void detectaLaFuenteSinQueElUsuarioLaIndique(Fuente esperada, String cabecera) {
    var resultado = LECTOR.leer(bytes(cabecera + "\n"), Optional.empty());

    assertThat(resultado.fuente()).isEqualTo(esperada);
    assertThat(resultado.filasLeidas()).isZero();
  }

  @Test
  void laDeteccionNoDependeDeMayusculasNiDelOrdenDeLasColumnas() {
    String cabecera = "UBIGEO_DOMICILIO,Sexo,FECHA_NACIMIENTO,apellido_materno,apellido_paterno,"
        + "nombres,DNI,Id_Registro";

    assertThat(LECTOR.leer(bytes(cabecera + "\n"), Optional.empty()).fuente()).isEqualTo(Fuente.MINSA);
  }

  @Test
  void unaCabeceraDeOtraFuenteNoSeReconoce() {
    assertThatThrownBy(() -> LECTOR.leer(bytes("a,b,c\n1,2,3\n"), Optional.empty()))
        .isInstanceOf(CsvInvalidoException.class)
        .hasMessageContaining("indícala con el campo fuente");
  }

  @Test
  void conLaFuenteIndicadaNoSeDetectaNada() {
    var resultado = LECTOR.leer(bytes(CABECERA_MINSA + "\n"), Optional.of(Fuente.MINSA));

    assertThat(resultado.fuente()).isEqualTo(Fuente.MINSA);
  }

  // ---- Archivos que no sirven ----

  @ParameterizedTest
  @ValueSource(strings = {"", "   ", "\n\n", "﻿"})
  void unArchivoVacioSeRechaza(String contenido) {
    assertThatThrownBy(() -> LECTOR.leer(bytes(contenido), Optional.of(Fuente.MINSA)))
        .isInstanceOf(CsvInvalidoException.class)
        .hasMessage("el archivo está vacío");
    assertThatThrownBy(() -> LECTOR.leer(bytes(contenido), Optional.empty()))
        .isInstanceOf(CsvInvalidoException.class)
        .hasMessage("el archivo está vacío");
  }

  @Test
  void unaFuenteIndicadaConColumnasDeOtraSeRechazaYDiceCualesFaltan() {
    assertThatThrownBy(() -> LECTOR.leer(bytes(CABECERA_MINAGRI + "\n"), Optional.of(Fuente.MINSA)))
        .isInstanceOf(CsvInvalidoException.class)
        .hasMessageStartingWith("el archivo no tiene las columnas de MINSA: faltan ")
        .hasMessageContaining("apellido_paterno");
  }

  @Test
  void unaCabeceraSinLasColumnasObligatoriasSeRechaza() {
    String cabecera = "id_registro,dni,nombres\n";

    assertThatThrownBy(() -> LECTOR.leer(bytes(cabecera), Optional.of(Fuente.MINSA)))
        .isInstanceOf(CsvInvalidoException.class)
        .hasMessageContaining("fecha_nacimiento");
  }

  @Test
  void dosColumnasConElMismoNombreSeRechazan() {
    String cabecera = CABECERA_MINSA + ",dni\n";

    assertThatThrownBy(() -> LECTOR.leer(bytes(cabecera), Optional.of(Fuente.MINSA)))
        .isInstanceOf(CsvInvalidoException.class)
        .hasMessage("el archivo tiene columnas repetidas");
  }

  @Test
  void comillasSinCerrarEsUnCsvMalFormado() {
    String csv = CABECERA_MINSA + "\nMINSA-1,12345678,\"Ana,Rojas,Vilca,1975-11-15,F,090101\n";

    assertThatThrownBy(() -> LECTOR.leer(bytes(csv), Optional.of(Fuente.MINSA)))
        .isInstanceOf(CsvInvalidoException.class)
        .hasMessage("el archivo no es un CSV bien formado");
  }

  @Test
  void soloLaCabeceraEsUnArchivoValidoSinFilas() {
    var resultado = LECTOR.leer(bytes(CABECERA_PRODUCE + "\n"), Optional.of(Fuente.PRODUCE));

    assertThat(resultado.registros()).isEmpty();
    assertThat(resultado.rechazadas()).isEmpty();
  }

  @Test
  void ignoraLasLineasEnBlancoYLaFilaFinalSinSaltoDeLinea() {
    String csv =
        CABECERA_MINSA
            + "\n\nMINSA-1,12345678,Ana,Rojas,Vilca,1975-11-15,F,090101\n\n"
            + "MINSA-2,87654321,Luis,Mendoza,Rojas,1982-09-09,M,150101";

    var resultado = LECTOR.leer(bytes(csv), Optional.of(Fuente.MINSA));

    assertThat(resultado.registros()).hasSize(2);
    assertThat(resultado.rechazadas()).isEmpty();
  }

  @Test
  void unValorEntreComillasPuedeLlevarElSeparadorYSaltosDeLinea() {
    String csv = CABECERA_MINSA + "\nMINSA-1,12345678,\"Ana, la \nsegunda\",Rojas,Vilca,1975-11-15,F,090101\n";

    var resultado = LECTOR.leer(bytes(csv), Optional.of(Fuente.MINSA));

    assertThat(resultado.registros().get(0).nombres()).isEqualTo("Ana, la segunda");
  }

  @Test
  void elMensajeDeUnArchivoRechazadoNoIncluyeSuContenido() {
    String csv = CABECERA_MINSA + "\nMINSA-1,12345678,\"Ana Secreta,Rojas,Vilca,1975-11-15,F,090101\n";

    assertThatThrownBy(() -> LECTOR.leer(bytes(csv), Optional.of(Fuente.MINSA)))
        .satisfies(e -> assertThat(e.getMessage()).doesNotContain("Secreta", "12345678"));
  }
}
