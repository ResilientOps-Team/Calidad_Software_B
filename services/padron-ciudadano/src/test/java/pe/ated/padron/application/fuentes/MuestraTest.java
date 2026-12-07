package pe.ated.padron.application.fuentes;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Inconsistencia;
import pe.ated.padron.domain.RegistroFuente;

/**
 * Los tres formatos reales, tal como los genera {@code data/generador}: separador, codificación,
 * fin de línea, apellidos y fechas distintos en cada uno (PAD-07).
 */
class MuestraTest {

  private static final Path MUESTRA = Path.of("..", "..", "data", "generador", "muestra");

  private static byte[] archivo(String nombre) throws IOException {
    return Files.readAllBytes(MUESTRA.resolve(nombre));
  }

  @ParameterizedTest(name = "{0}: {2} filas de {1}")
  @CsvSource({
    "MINSA, minsa_pacientes.csv, 101",
    "MINAGRI, minagri_productores.csv, 92",
    "PRODUCE, produce_administrados.csv, 44",
  })
  void leeTodasLasFilasDeLaMuestraSinRechazarNinguna(Fuente fuente, String archivo, int filas)
      throws IOException {
    var resultado = LectorDePrueba.LECTOR.leer(archivo(archivo), Optional.empty());

    assertThat(resultado.fuente()).isEqualTo(fuente);
    assertThat(resultado.rechazadas()).isEmpty();
    assertThat(resultado.registros()).hasSize(filas);
    assertThat(resultado.registros()).allSatisfy(r -> assertThat(r.fuente()).isEqualTo(fuente));
  }

  @ParameterizedTest(name = "{0}")
  @CsvSource({"minsa_pacientes.csv", "minagri_productores.csv", "produce_administrados.csv"})
  void todaFilaTieneLoMinimoParaConsolidar(String archivo) throws IOException {
    var registros = LectorDePrueba.LECTOR.leer(archivo(archivo), Optional.empty()).registros();

    assertThat(registros)
        .allSatisfy(
            r -> {
              assertThat(r.codigoOrigen()).matches("^(MINSA|MINAGRI|PRODUCE)-[0-9]{7}$");
              assertThat(r.nombres()).isNotBlank();
              assertThat(r.apellidoPaterno()).isNotBlank();
              assertThat(r.dni()).satisfiesAnyOf(d -> assertThat(d).isNull(), d -> assertThat(d).matches("[0-9]{8}"));
              assertThat(r.datos()).isNotEmpty();
            });
  }

  @Test
  void losUbigeosDeLasTresFuentesSeResuelvenAlCatalogoDelInei() throws IOException {
    for (String archivo :
        new String[] {"minsa_pacientes.csv", "minagri_productores.csv", "produce_administrados.csv"}) {
      var registros = LectorDePrueba.LECTOR.leer(archivo(archivo), Optional.empty()).registros();

      assertThat(registros)
          .as(archivo)
          .allSatisfy(
              r -> {
                assertThat(r.ubigeo()).isNotNull();
                assertThat(LectorDePrueba.UBIGEOS.existe(r.ubigeo())).isTrue();
                assertThat(r.inconsistencias())
                    .doesNotContain(
                        Inconsistencia.UBIGEO_DESCONOCIDO, Inconsistencia.UBIGEO_FALTANTE);
              });
    }
  }

  @Test
  void todosLosMinagriSonProductoresConCorreoValido() throws IOException {
    var registros =
        LectorDePrueba.LECTOR.leer(archivo("minagri_productores.csv"), Optional.empty()).registros();

    assertThat(registros)
        .allSatisfy(
            r -> {
              assertThat(r.productor()).isNotNull();
              assertThat(r.productor().correo()).matches("^[^@\\s]+@[^@\\s]+$");
              assertThat(r.productor().cultivo()).isEqualTo(r.productor().cultivo().toLowerCase());
              assertThat(r.productor().departamento()).isEqualTo(r.productor().departamento().toUpperCase());
              assertThat(r.productor().hectareas()).isNotNull().isPositive();
              assertThat(r.productor().celular()).matches("^9[0-9]{8}$");
            });
  }

  @Test
  void anotaLosErroresQueElGeneradorIntrodujoAPropositoYSoloEsos() throws IOException {
    // data/generador/muestra/resumen.json: 12 dni_faltante, 1 dni_sin_cero, 2 fecha_faltante.
    var todos = new java.util.ArrayList<RegistroFuente>();
    for (String archivo :
        new String[] {"minsa_pacientes.csv", "minagri_productores.csv", "produce_administrados.csv"}) {
      todos.addAll(LectorDePrueba.LECTOR.leer(archivo(archivo), Optional.empty()).registros());
    }

    assertThat(contar(todos, Inconsistencia.DNI_FALTANTE)).isEqualTo(12);
    assertThat(contar(todos, Inconsistencia.DNI_SIN_CEROS)).isEqualTo(1);
    assertThat(contar(todos, Inconsistencia.FECHA_FALTANTE)).isEqualTo(2);
    assertThat(contar(todos, Inconsistencia.APELLIDOS_JUNTOS)).isEqualTo(9);
  }

  private static long contar(java.util.List<RegistroFuente> registros, String inconsistencia) {
    return registros.stream().filter(r -> r.inconsistencias().contains(inconsistencia)).count();
  }
}
