package pe.ated.padron.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatIllegalArgumentException;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.anyDouble;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;
import static pe.ated.padron.domain.Ejemplos.NACIMIENTO;
import static pe.ated.padron.domain.Ejemplos.ciudadano;
import static pe.ated.padron.domain.Ejemplos.conDni;
import static pe.ated.padron.domain.Ejemplos.sinDni;

import java.time.LocalDate;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import pe.ated.padron.domain.MotorCoincidencias.ParSimilar;
import pe.ated.padron.domain.MotorCoincidencias.RegistroComparable;

/** El motor se reemplaza por un mock: aquí solo se prueban las reglas de fusión. */
class PoliticaFusionTest {

  private MotorCoincidencias motor;
  private PoliticaFusion politica;

  @BeforeEach
  void preparar() {
    motor = mock(MotorCoincidencias.class);
    politica = new PoliticaFusion(motor);
  }

  // ---- Mismo DNI → misma persona ----

  @Test
  void elMismoDniEsLaMismaPersonaAunqueLosNombresDifieran() {
    var minsa = conDni("MINSA-1", "12345678", "José Luis", "Núñez");
    var produce = conDni("PRODUCE-1", "12345678", "JOSE", "NUNES");
    var otro = conDni("MINSA-2", "87654321", "Rosa", "Flores");

    var resultado = politica.consolidar(List.of(minsa, produce, otro), List.of());

    assertThat(resultado.grupos()).hasSize(2);
    assertThat(resultado.grupos().get(0).registros()).containsExactly(minsa, produce);
    assertThat(resultado.grupos().get(1).registros()).containsExactly(otro);
    assertThat(resultado.grupos()).allMatch(Consolidacion.Grupo::esNuevo);
  }

  @Test
  void conDniEnTodosLosRegistrosNoSeConsultaAlMotor() {
    politica.consolidar(
        List.of(conDni("A", "12345678", "Ana", "Torres"), conDni("B", "12345678", "Ana", "Torres")),
        List.of());

    verifyNoInteractions(motor);
  }

  @Test
  void unRegistroConElDniDeUnaPersonaExistenteSeAsociaAEsaPersona() {
    var existente = ciudadano("12345678", "Ana María", "Torres", NACIMIENTO);
    var registro = conDni("MINSA-9", "12345678", "ANA", "TORRES");

    var resultado = politica.consolidar(List.of(registro), List.of(existente));

    assertThat(resultado.grupos()).hasSize(1);
    assertThat(resultado.grupos().get(0).ciudadanoExistente()).isEqualTo(existente.id());
    assertThat(resultado.grupos().get(0).registros()).containsExactly(registro);
    verifyNoInteractions(motor);
  }

  @Test
  void unaPersonaExistenteSinRegistrosNuevosNoApareceEnElResultado() {
    var existente = ciudadano("12345678", "Ana", "Torres", NACIMIENTO);

    var resultado = politica.consolidar(List.of(conDni("B", "87654321", "Luis", "Rojas")), List.of(existente));

    assertThat(resultado.grupos()).hasSize(1);
    assertThat(resultado.grupos().get(0).esNuevo()).isTrue();
  }

  // ---- Sin DNI → similitud del motor ≥ 0,92 + misma fecha de nacimiento ----

  @Test
  void sinDniSeFusionaSiElMotorLoVeParecidoYLaFechaCoincide() {
    var conDni = conDni("MINSA-1", "12345678", "José", "Núñez");
    var sinDni = sinDni("MINAGRI-1", "JOSE", "NUNEZ", NACIMIENTO);
    when(motor.agrupar(anyList(), anyDouble()))
        .thenAnswer(inv -> List.of(new ParSimilar("n0", "n1", 0.9644)));

    var resultado = politica.consolidar(List.of(conDni, sinDni), List.of());

    assertThat(resultado.grupos()).hasSize(1);
    assertThat(resultado.grupos().get(0).registros()).containsExactly(conDni, sinDni);
    assertThat(resultado.llamadasAlMotor()).isEqualTo(1);
  }

  @Test
  void alMotorSeLePideElUmbralDe092() {
    when(motor.agrupar(anyList(), anyDouble())).thenReturn(List.of());

    politica.consolidar(
        List.of(sinDni("A", "Ana", "Torres", NACIMIENTO), sinDni("B", "Ana", "Torres", NACIMIENTO)),
        List.of());

    verify(motor).agrupar(anyList(), eq(0.92));
  }

  @Test
  void elMotorRecibeLosNombresTalComoVienenConIdsAscii() {
    when(motor.agrupar(anyList(), anyDouble())).thenReturn(List.of());
    var a = sinDni("A", "José Luis", "Núñez", NACIMIENTO);
    var b = sinDni("B", "JOSE LUIS", "NUNEZ", NACIMIENTO);

    politica.consolidar(List.of(a, b), List.of());

    @SuppressWarnings("unchecked")
    ArgumentCaptor<List<RegistroComparable>> enviado = ArgumentCaptor.forClass(List.class);
    verify(motor).agrupar(enviado.capture(), anyDouble());
    assertThat(enviado.getValue())
        .containsExactly(
            new RegistroComparable("n0", "José Luis", "Núñez", null, NACIMIENTO),
            new RegistroComparable("n1", "JOSE LUIS", "NUNEZ", null, NACIMIENTO));
    assertThat(enviado.getValue()).allSatisfy(r -> assertThat(r.id()).matches("^[A-Za-z0-9._-]{1,64}$"));
  }

  @Test
  void unParConScoreMenorAlUmbralSeIgnoraAunqueElMotorLoDevuelva() {
    when(motor.agrupar(anyList(), anyDouble()))
        .thenReturn(List.of(new ParSimilar("n0", "n1", 0.9199)));

    var resultado =
        politica.consolidar(
            List.of(sinDni("A", "Ana", "Torres", NACIMIENTO), sinDni("B", "Anita", "Torre", NACIMIENTO)),
            List.of());

    assertThat(resultado.grupos()).hasSize(2);
  }

  @Test
  void unParConScoreExactamenteIgualAlUmbralSeFusiona() {
    when(motor.agrupar(anyList(), anyDouble())).thenReturn(List.of(new ParSimilar("n0", "n1", 0.92)));

    var resultado =
        politica.consolidar(
            List.of(sinDni("A", "Ana", "Torres", NACIMIENTO), sinDni("B", "Anna", "Torres", NACIMIENTO)),
            List.of());

    assertThat(resultado.grupos()).hasSize(1);
  }

  @Test
  void conFechasDistintasNoSeConsultaAlMotorNiSeFusiona() {
    var a = sinDni("A", "Ana", "Torres", LocalDate.of(1985, 3, 14));
    var b = sinDni("B", "Ana", "Torres", LocalDate.of(1990, 7, 2));

    var resultado = politica.consolidar(List.of(a, b), List.of());

    assertThat(resultado.grupos()).hasSize(2);
    verifyNoInteractions(motor);
  }

  @Test
  void unParQueElMotorDevuelveConFechasDistintasSeIgnora() {
    // El motor no mira la fecha: aunque un mock mal portado devolviera el par, la política lo descarta.
    var a = sinDni("A", "Ana", "Torres", LocalDate.of(1985, 3, 14));
    var b = sinDni("B", "Ana", "Torres", LocalDate.of(1985, 3, 15));
    when(motor.agrupar(anyList(), anyDouble())).thenReturn(List.of(new ParSimilar("n0", "n1", 0.99)));

    var resultado = politica.consolidar(List.of(a, b), List.of());

    assertThat(resultado.grupos()).hasSize(2);
  }

  @Test
  void sinFechaNoSePuedeFusionarYNoSeEnviaAlMotor() {
    var a = sinDni("A", "Ana", "Torres", null);
    var b = sinDni("B", "Ana", "Torres", null);

    var resultado = politica.consolidar(List.of(a, b), List.of());

    assertThat(resultado.grupos()).hasSize(2);
    verifyNoInteractions(motor);
  }

  @Test
  void unaPersonaSinDniSeAsociaAUnaExistenteConLaMismaFecha() {
    var existente = ciudadano("12345678", "Ana María", "Torres", NACIMIENTO);
    var registro = sinDni("MINAGRI-3", "ANA MARIA", "TORRES", NACIMIENTO);
    when(motor.agrupar(anyList(), anyDouble())).thenReturn(List.of(new ParSimilar("n0", "n1", 0.9788)));

    var resultado = politica.consolidar(List.of(registro), List.of(existente));

    assertThat(resultado.grupos()).hasSize(1);
    assertThat(resultado.grupos().get(0).ciudadanoExistente()).isEqualTo(existente.id());
  }

  // ---- Lo que nunca se fusiona ----

  @Test
  void dosDniDistintosNuncaSeFusionanAunqueElMotorLosVeaIguales() {
    var a = conDni("MINSA-1", "11111111", "Juan", "Quispe");
    var b = conDni("MINSA-2", "22222222", "Juan", "Quispe");
    var sinDni = sinDni("MINAGRI-1", "Juan", "Quispe", NACIMIENTO);
    when(motor.agrupar(anyList(), anyDouble()))
        .thenReturn(List.of(new ParSimilar("n0", "n1", 1.0), new ParSimilar("n0", "n2", 1.0)));

    var resultado = politica.consolidar(List.of(a, b, sinDni), List.of());

    assertThat(resultado.grupos()).hasSize(2);
    assertThat(resultado.fusionesRechazadas()).isEqualTo(1);
  }

  @Test
  void siUnRegistroSinDniEncajaConDosPersonasSeUneALaMasParecida() {
    var a = conDni("MINSA-1", "11111111", "Juan", "Quispe");
    var b = conDni("MINSA-2", "22222222", "Juana", "Quispe");
    var sinDni = sinDni("MINAGRI-1", "Juan", "Quispe", NACIMIENTO);
    when(motor.agrupar(anyList(), anyDouble()))
        .thenReturn(List.of(new ParSimilar("n0", "n2", 1.0), new ParSimilar("n1", "n2", 0.93)));

    var resultado = politica.consolidar(List.of(a, b, sinDni), List.of());

    assertThat(resultado.grupos()).hasSize(2);
    assertThat(resultado.grupos().get(0).registros()).containsExactly(a, sinDni);
    assertThat(resultado.grupos().get(1).registros()).containsExactly(b);
    assertThat(resultado.fusionesRechazadas()).isEqualTo(1);
  }

  @Test
  void dosPersonasQueYaExistenNoSeFusionanEntreSi() {
    var uno = ciudadano(null, "Ana", "Torres", NACIMIENTO);
    var dos = ciudadano(null, "Anna", "Torres", NACIMIENTO);
    var nuevo = sinDni("MINAGRI-1", "Ana", "Torres", NACIMIENTO);
    when(motor.agrupar(anyList(), anyDouble()))
        .thenReturn(List.of(new ParSimilar("n0", "n1", 0.99), new ParSimilar("n0", "n2", 0.98)));

    var resultado = politica.consolidar(List.of(nuevo), List.of(uno, dos));

    assertThat(resultado.grupos()).hasSize(1);
    assertThat(resultado.grupos().get(0).ciudadanoExistente()).isEqualTo(uno.id());
    assertThat(resultado.fusionesRechazadas()).isEqualTo(1);
  }

  @Test
  void laCadenaAaBbCcFusionaLasTresPersonasSinDni() {
    var a = sinDni("A", "Jose", "Nunez", NACIMIENTO);
    var b = sinDni("B", "Josee", "Nunez", NACIMIENTO);
    var c = sinDni("C", "Joseee", "Nunez", NACIMIENTO);
    when(motor.agrupar(anyList(), anyDouble()))
        .thenReturn(List.of(new ParSimilar("n0", "n1", 0.95), new ParSimilar("n1", "n2", 0.94)));

    var resultado = politica.consolidar(List.of(a, b, c), List.of());

    assertThat(resultado.grupos()).hasSize(1);
    assertThat(resultado.grupos().get(0).registros()).containsExactly(a, b, c);
  }

  @Test
  void unParConUnIdDesconocidoSeIgnora() {
    when(motor.agrupar(anyList(), anyDouble())).thenReturn(List.of(new ParSimilar("n0", "x9", 0.99)));

    var resultado =
        politica.consolidar(
            List.of(sinDni("A", "Ana", "Torres", NACIMIENTO), sinDni("B", "Ana", "Torres", NACIMIENTO)),
            List.of());

    assertThat(resultado.grupos()).hasSize(2);
  }

  // ---- Lotes ----

  @Test
  void laConsultaAlMotorSeParteEnLotesSinSepararUnaMismaFecha() {
    var enero1a = sinDni("A", "Ana", "Torres", LocalDate.of(1990, 1, 1));
    var enero1b = sinDni("B", "Ana", "Torres", LocalDate.of(1990, 1, 1));
    var enero2a = sinDni("C", "Eva", "Rojas", LocalDate.of(1990, 1, 2));
    var enero2b = sinDni("D", "Eva", "Rojas", LocalDate.of(1990, 1, 2));
    when(motor.agrupar(anyList(), anyDouble())).thenReturn(List.of());
    var conLotesDeTres = new PoliticaFusion(motor, 3);

    var resultado = conLotesDeTres.consolidar(List.of(enero1a, enero2a, enero1b, enero2b), List.of());

    @SuppressWarnings("unchecked")
    ArgumentCaptor<List<RegistroComparable>> lotes = ArgumentCaptor.forClass(List.class);
    verify(motor, times(2)).agrupar(lotes.capture(), anyDouble());
    assertThat(lotes.getAllValues()).allSatisfy(l -> assertThat(l).hasSize(2));
    assertThat(lotes.getAllValues().get(0)).extracting(RegistroComparable::fechaNacimiento)
        .containsOnly(LocalDate.of(1990, 1, 1));
    assertThat(resultado.llamadasAlMotor()).isEqualTo(2);
  }

  @Test
  void ningunLoteSuperaElMaximoAunqueUnaFechaTengaMasRegistros() {
    when(motor.agrupar(anyList(), anyDouble())).thenReturn(List.of());
    var registros =
        List.of(
            sinDni("A", "Ana", "Torres", NACIMIENTO),
            sinDni("B", "Ana", "Torres", NACIMIENTO),
            sinDni("C", "Ana", "Torres", NACIMIENTO),
            sinDni("D", "Ana", "Torres", NACIMIENTO),
            sinDni("E", "Ana", "Torres", NACIMIENTO));

    new PoliticaFusion(motor, 2).consolidar(registros, List.of());

    @SuppressWarnings("unchecked")
    ArgumentCaptor<List<RegistroComparable>> lotes = ArgumentCaptor.forClass(List.class);
    verify(motor, times(2)).agrupar(lotes.capture(), anyDouble());
    assertThat(lotes.getAllValues()).allSatisfy(l -> assertThat(l.size()).isLessThanOrEqualTo(2));
  }

  @Test
  void elLoteMaximoPorDefectoEsElDelMotor() {
    assertThat(PoliticaFusion.TAMANO_MAXIMO_LOTE).isEqualTo(10_000);
    assertThat(PoliticaFusion.UMBRAL_SIMILITUD).isEqualTo(0.92);
  }

  @Test
  void unLoteDeMenosDeDosRegistrosNoTieneSentido() {
    assertThatIllegalArgumentException().isThrownBy(() -> new PoliticaFusion(motor, 1));
  }

  // ---- Fallos del motor ----

  @Test
  void siElMotorNoResponderLaExcepcionLlegaAlCaso() {
    when(motor.agrupar(anyList(), anyDouble())).thenThrow(new MotorNoDisponibleException("sin respuesta"));

    assertThatThrownBy(
            () ->
                politica.consolidar(
                    List.of(sinDni("A", "Ana", "Torres", NACIMIENTO), sinDni("B", "Ana", "Torres", NACIMIENTO)),
                    List.of()))
        .isInstanceOf(MotorNoDisponibleException.class);
  }

  @Test
  void sinRegistrosNoHayNadaQueHacer() {
    var resultado = politica.consolidar(List.of(), List.of(ciudadano("12345678", "Ana", "Torres", NACIMIENTO)));

    assertThat(resultado.grupos()).isEmpty();
    verify(motor, never()).agrupar(anyList(), anyDouble());
  }
}
