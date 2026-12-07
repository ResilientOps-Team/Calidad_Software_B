package pe.ated.padron.application;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyCollection;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import java.math.BigDecimal;
import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.function.Supplier;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import pe.ated.padron.application.puertos.CiudadanosRepositorio;
import pe.ated.padron.application.puertos.ImportacionesRepositorio;
import pe.ated.padron.application.puertos.ProductoresRepositorio;
import pe.ated.padron.application.puertos.RegistrosRepositorio;
import pe.ated.padron.application.puertos.UnidadDeTrabajo;
import pe.ated.padron.domain.Ciudadano;
import pe.ated.padron.domain.DatosProductor;
import pe.ated.padron.domain.DniDuplicadoException;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Importacion;
import pe.ated.padron.domain.MotorCoincidencias;
import pe.ated.padron.domain.MotorNoDisponibleException;
import pe.ated.padron.domain.PoliticaFusion;
import pe.ated.padron.domain.RegistroFuente;
import pe.ated.padron.domain.RegistroGuardado;

class ConsolidarImportacionTest {

  private static final Instant AHORA = Instant.parse("2026-12-06T10:00:00Z");
  private static final LocalDate NACIMIENTO = LocalDate.of(1985, 3, 14);

  private final ImportacionesRepositorio importaciones = mock(ImportacionesRepositorio.class);
  private final RegistrosRepositorio registros = mock(RegistrosRepositorio.class);
  private final CiudadanosRepositorio ciudadanos = mock(CiudadanosRepositorio.class);
  private final ProductoresRepositorio productores = mock(ProductoresRepositorio.class);
  private final UnidadDeTrabajo unidad =
      new UnidadDeTrabajo() {
        @Override
        public <T> T ejecutar(Supplier<T> trabajo) {
          return trabajo.get();
        }
      };

  private MotorCoincidencias motor = (lote, umbral) -> List.of();
  private final UUID importacionId = UUID.randomUUID();
  private final Importacion pendiente =
      Importacion.nueva(importacionId, Fuente.MINSA, 2, 0, List.of(), AHORA.minusSeconds(60));

  private ConsolidarImportacion consolidar() {
    return new ConsolidarImportacion(
        importaciones,
        registros,
        ciudadanos,
        productores,
        unidad,
        new PoliticaFusion((lote, umbral) -> motor.agrupar(lote, umbral), 100),
        Clock.fixed(AHORA, ZoneOffset.UTC));
  }

  private static RegistroFuente registro(String codigo, String dni, String nombres) {
    return registro(codigo, dni, nombres, NACIMIENTO, null);
  }

  private static RegistroFuente registro(
      String codigo, String dni, String nombres, LocalDate fecha, DatosProductor productor) {
    return new RegistroFuente(
        Fuente.MINSA, codigo, dni, nombres, "TORRES", null, fecha, null, productor, Map.of(), Set.of());
  }

  private List<RegistroGuardado> guardar(RegistroFuente... filas) {
    List<RegistroGuardado> guardados =
        java.util.Arrays.stream(filas)
            .map(f -> new RegistroGuardado(UUID.randomUUID(), importacionId, null, AHORA, f))
            .toList();
    when(importaciones.buscar(importacionId)).thenReturn(Optional.of(pendiente));
    when(registros.pendientes(importacionId)).thenReturn(guardados);
    when(ciudadanos.candidatos(anyCollection(), anyCollection())).thenReturn(List.of());
    return guardados;
  }

  @Test
  void cadaRegistroDistintoCreaUnaPersonaNueva() {
    List<RegistroGuardado> guardados =
        guardar(registro("A", "42388604", "ANA"), registro("B", "10000001", "LUIS"));

    Importacion resultado = consolidar().ejecutar(importacionId);

    assertThat(resultado.ciudadanosNuevos()).isEqualTo(2);
    assertThat(resultado.duplicadosFusionados()).isZero();
    assertThat(resultado.estaPendiente()).isFalse();
    assertThat(resultado.completadaEn()).isEqualTo(AHORA);
    @SuppressWarnings("unchecked")
    ArgumentCaptor<List<Ciudadano>> creadas = ArgumentCaptor.forClass(List.class);
    verify(ciudadanos).crearTodas(creadas.capture(), eq(AHORA));
    assertThat(creadas.getValue()).extracting(Ciudadano::dni).containsExactly("42388604", "10000001");
    @SuppressWarnings("unchecked")
    ArgumentCaptor<Map<UUID, UUID>> asociacion = ArgumentCaptor.forClass(Map.class);
    verify(registros).asociar(asociacion.capture());
    assertThat(asociacion.getValue().keySet())
        .containsExactlyInAnyOrder(guardados.get(0).id(), guardados.get(1).id());
    assertThat(asociacion.getValue().values()).doesNotHaveDuplicates();
    verify(importaciones).actualizar(resultado);
  }

  @Test
  void dosRegistrosConElMismoDniSonUnaSolaPersona() {
    List<RegistroGuardado> guardados =
        guardar(registro("A", "42388604", "ANA"), registro("B", "42388604", "ANA MARIA"));

    Importacion resultado = consolidar().ejecutar(importacionId);

    assertThat(resultado.ciudadanosNuevos()).isEqualTo(1);
    assertThat(resultado.duplicadosFusionados()).isEqualTo(1);
    @SuppressWarnings("unchecked")
    ArgumentCaptor<Map<UUID, UUID>> asociacion = ArgumentCaptor.forClass(Map.class);
    verify(registros).asociar(asociacion.capture());
    assertThat(asociacion.getValue().get(guardados.get(0).id()))
        .isEqualTo(asociacion.getValue().get(guardados.get(1).id()));
    @SuppressWarnings("unchecked")
    ArgumentCaptor<List<Ciudadano>> creadas = ArgumentCaptor.forClass(List.class);
    verify(ciudadanos).crearTodas(creadas.capture(), eq(AHORA));
    assertThat(creadas.getValue()).hasSize(1);
    assertThat(creadas.getValue().get(0).nombres()).isEqualTo("ANA MARIA");
  }

  @Test
  void unRegistroSinDniSeFusionaSiElMotorLoVeParecidoYLaFechaCoincide() {
    motor =
        (lote, umbral) ->
            List.of(new MotorCoincidencias.ParSimilar(lote.get(0).id(), lote.get(1).id(), 0.97));
    guardar(registro("A", null, "ANA MARIA"), registro("B", null, "ANA MARIA."));

    Importacion resultado = consolidar().ejecutar(importacionId);

    assertThat(resultado.ciudadanosNuevos()).isEqualTo(1);
    assertThat(resultado.duplicadosFusionados()).isEqualTo(1);
  }

  @Test
  void unRegistroDeUnaPersonaQueYaExisteSeAsociaYLaCompleta() {
    Ciudadano existente =
        new Ciudadano(UUID.randomUUID(), "42388604", "ANA", "TORRES", null, null, null);
    when(importaciones.buscar(importacionId)).thenReturn(Optional.of(pendiente));
    List<RegistroGuardado> guardados =
        List.of(
            new RegistroGuardado(
                UUID.randomUUID(),
                importacionId,
                null,
                AHORA,
                registro("B", "42388604", "ANA", NACIMIENTO, null)));
    when(registros.pendientes(importacionId)).thenReturn(guardados);
    when(ciudadanos.candidatos(anyCollection(), anyCollection())).thenReturn(List.of(existente));

    Importacion resultado = consolidar().ejecutar(importacionId);

    assertThat(resultado.ciudadanosNuevos()).isZero();
    assertThat(resultado.duplicadosFusionados()).isEqualTo(1);
    verify(ciudadanos, never()).crearTodas(any(), any());
    ArgumentCaptor<Ciudadano> completada = ArgumentCaptor.forClass(Ciudadano.class);
    verify(ciudadanos).actualizar(completada.capture());
    assertThat(completada.getValue().fechaNacimiento()).isEqualTo(NACIMIENTO);
    verify(registros).asociar(Map.of(guardados.get(0).id(), existente.id()));
  }

  @Test
  void siElRegistroNoAportaNadaNuevoNoSeActualizaLaPersona() {
    Ciudadano existente =
        new Ciudadano(UUID.randomUUID(), "42388604", "ANA", "TORRES", null, NACIMIENTO, null);
    when(importaciones.buscar(importacionId)).thenReturn(Optional.of(pendiente));
    when(registros.pendientes(importacionId))
        .thenReturn(
            List.of(
                new RegistroGuardado(
                    UUID.randomUUID(), importacionId, null, AHORA, registro("B", "42388604", "ANA"))));
    when(ciudadanos.candidatos(anyCollection(), anyCollection())).thenReturn(List.of(existente));

    consolidar().ejecutar(importacionId);

    verify(ciudadanos, never()).actualizar(any());
  }

  @Test
  void guardaLosDatosDeProductorCombinandoLosRegistrosDeLaPersona() {
    DatosProductor sinCorreo =
        new DatosProductor("maiz", "LIMA", new BigDecimal("2.50"), null, null);
    DatosProductor conCorreo =
        new DatosProductor("papa", "CUSCO", null, "987654321", "ana@example.org");
    guardar(
        registro("A", "42388604", "ANA", NACIMIENTO, sinCorreo),
        registro("B", "42388604", "ANA", NACIMIENTO, conCorreo),
        registro("C", "10000001", "LUIS"));

    consolidar().ejecutar(importacionId);

    @SuppressWarnings("unchecked")
    ArgumentCaptor<Map<UUID, DatosProductor>> guardado = ArgumentCaptor.forClass(Map.class);
    verify(productores).guardarTodos(guardado.capture());
    // Solo la persona con datos de productor: Luis no trae ninguno.
    assertThat(guardado.getValue().values())
        .containsExactly(
            new DatosProductor(
                "maiz", "LIMA", new BigDecimal("2.50"), "987654321", "ana@example.org"));
  }

  @Test
  void unaImportacionYaCompletadaSeDevuelveSinTocarNada() {
    Importacion hecha = pendiente.completada(1, 0, AHORA);
    when(importaciones.buscar(importacionId)).thenReturn(Optional.of(hecha));

    assertThat(consolidar().ejecutar(importacionId)).isSameAs(hecha);

    verifyNoInteractions(registros, ciudadanos, productores);
  }

  @Test
  void unaImportacionSinRegistrosValidosSeCompletaSinConsultarAlMotor() {
    motor =
        (lote, umbral) -> {
          throw new AssertionError("no debía consultar al motor");
        };
    guardar();

    Importacion resultado = consolidar().ejecutar(importacionId);

    assertThat(resultado.estaPendiente()).isFalse();
    assertThat(resultado.ciudadanosNuevos()).isZero();
  }

  @Test
  void siElMotorNoRespondeNoSeEscribeNada() {
    motor =
        (lote, umbral) -> {
          throw new MotorNoDisponibleException("caído");
        };
    guardar(registro("A", null, "ANA"), registro("B", null, "ANA"));

    assertThatThrownBy(() -> consolidar().ejecutar(importacionId))
        .isInstanceOf(MotorNoDisponibleException.class);

    verify(ciudadanos, never()).crearTodas(any(), any());
    verify(registros, never()).asociar(any());
    verify(importaciones, never()).actualizar(any());
  }

  @Test
  void unaImportacionInexistenteNoSeEncuentra() {
    when(importaciones.buscar(importacionId)).thenReturn(Optional.empty());

    assertThatThrownBy(() -> consolidar().ejecutar(importacionId))
        .isInstanceOf(NoEncontradoException.class);
  }

  @Test
  void siOtraInstanciaCreoALaMismaPersonaSeVuelveAIntentar() {
    guardar(registro("A", "42388604", "ANA"));
    doThrow(new DniDuplicadoException(new RuntimeException()))
        .doNothing()
        .when(ciudadanos)
        .crearTodas(any(), any());

    Importacion resultado = consolidar().ejecutar(importacionId);

    assertThat(resultado.estaPendiente()).isFalse();
    verify(ciudadanos, times(2)).crearTodas(any(), any());
  }

  @Test
  void sePorrendeSiElDniSigueDuplicadoTrasLosIntentos() {
    guardar(registro("A", "42388604", "ANA"));
    doThrow(new DniDuplicadoException(new RuntimeException()))
        .when(ciudadanos)
        .crearTodas(any(), any());

    assertThatThrownBy(() -> consolidar().ejecutar(importacionId))
        .isInstanceOf(DniDuplicadoException.class);

    verify(ciudadanos, times(ConsolidarImportacion.INTENTOS)).crearTodas(any(), any());
  }
}
