package pe.ated.padron.application.fuentes;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.LocalDate;
import java.util.stream.Stream;
import org.junit.jupiter.api.Named;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import pe.ated.padron.domain.RegistroFuente;

/**
 * La misma persona, "José Luis Núñez Quispe", nacida el 14/03/1985 en San Isidro, escrita como la
 * escribe cada ministerio: debe quedar con la misma identidad sin importar el formato.
 */
class FormatosEquivalentesTest {

  static Stream<Arguments> formatos() {
    return Stream.of(
        Arguments.of(
            Named.of(
                "MINSA",
                LectorDePrueba.minsa(
                    "MINSA-1,12345678,José Luis,Núñez,Quispe,1985-03-14,M,150131"))),
        Arguments.of(
            Named.of(
                "MINAGRI",
                LectorDePrueba.minagri(
                    "MINAGRI-1;12345678;NÚÑEZ QUISPE;JOSÉ LUIS;14/03/1985;LIMA;LIMA;SAN ISIDRO;"
                        + "PAPA;2,5;987654321;jose@ated.test"))),
        Arguments.of(
            Named.of(
                "PRODUCE",
                LectorDePrueba.produce(
                    "PRODUCE-1|DNI|12345678|NÚÑEZ|QUISPE|JOSÉ LUIS|19850314|MASCULINO|150131|"
                        + "PESCA"))));
  }

  @ParameterizedTest(name = "{0}")
  @MethodSource("formatos")
  void cadaFormatoDaLaMismaIdentidad(ResultadoParseo resultado) {
    assertThat(resultado.rechazadas()).isEmpty();
    RegistroFuente r = resultado.registros().get(0);

    assertThat(r.dni()).isEqualTo("12345678");
    assertThat(r.nombres()).isEqualToIgnoringCase("José Luis");
    assertThat(r.apellidoPaterno()).isEqualToIgnoringCase("Núñez");
    assertThat(r.apellidoMaterno()).isEqualToIgnoringCase("Quispe");
    assertThat(r.fechaNacimiento()).isEqualTo(LocalDate.of(1985, 3, 14));
    assertThat(r.ubigeo()).isEqualTo("150131");
    assertThat(r.inconsistencias()).isEmpty();
  }
}
