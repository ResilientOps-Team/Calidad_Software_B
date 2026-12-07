package pe.ated.padron.application;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.nio.charset.StandardCharsets;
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
import pe.ated.padron.application.ConsultarCiudadanos.CiudadanoConLinaje;
import pe.ated.padron.application.fuentes.CatalogoUbigeo;
import pe.ated.padron.application.fuentes.CsvInvalidoException;
import pe.ated.padron.application.fuentes.LectorFuentes;
import pe.ated.padron.application.puertos.CalidadRepositorio;
import pe.ated.padron.application.puertos.CiudadanosRepositorio;
import pe.ated.padron.application.puertos.ImportacionesRepositorio;
import pe.ated.padron.application.puertos.ProductoresRepositorio;
import pe.ated.padron.application.puertos.RegistrosRepositorio;
import pe.ated.padron.application.puertos.UnidadDeTrabajo;
import pe.ated.padron.domain.Ciudadano;
import pe.ated.padron.domain.CiudadanoGuardado;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Importacion;
import pe.ated.padron.domain.MotorNoDisponibleException;
import pe.ated.padron.domain.PaginaProductores;
import pe.ated.padron.domain.RegistroFuente;
import pe.ated.padron.domain.RegistroGuardado;
import pe.ated.padron.domain.ReporteCalidad;

/** Los casos de uso que orquestan la consolidación, con los repositorios simulados. */
class CasosDeUsoTest {

  private static final Instant AHORA = Instant.parse("2026-12-06T10:00:00Z");
  private static final Clock RELOJ = Clock.fixed(AHORA, ZoneOffset.UTC);
  private static final String CABECERA_MINSA =
      "id_registro,dni,nombres,apellido_paterno,apellido_materno,fecha_nacimiento,sexo,"
          + "ubigeo_domicilio\n";

  private final ImportacionesRepositorio importaciones = mock(ImportacionesRepositorio.class);
  private final RegistrosRepositorio registros = mock(RegistrosRepositorio.class);
  private final CiudadanosRepositorio ciudadanos = mock(CiudadanosRepositorio.class);
  private final ConsolidarImportacion consolidar = mock(ConsolidarImportacion.class);
  private final UnidadDeTrabajo unidad =
      new UnidadDeTrabajo() {
        @Override
        public <T> T ejecutar(Supplier<T> trabajo) {
          return trabajo.get();
        }
      };

  private ImportarFuente importar() {
    return new ImportarFuente(
        new LectorFuentes(CatalogoUbigeo.cargar(), RELOJ),
        importaciones,
        registros,
        unidad,
        consolidar,
        RELOJ,
        (nanos, resultado) -> {});
  }

  private static byte[] csv(String... filas) {
    return (CABECERA_MINSA + String.join("\n", filas) + "\n").getBytes(StandardCharsets.UTF_8);
  }

  // ----- ImportarFuente

  @Test
  void importarGuardaLaImportacionYSusRegistrosAntesDeConsolidar() {
    Importacion consolidada = mock(Importacion.class);
    when(consolidar.ejecutar(any(UUID.class))).thenReturn(consolidada);

    Importacion resultado =
        importar()
            .ejecutar(
                csv(
                    "MINSA-1,42388604,Ana,Torres,Ramos,1985-03-14,F,150101",
                    ",,,,,,,"),
                Optional.empty());

    assertThat(resultado).isSameAs(consolidada);
    ArgumentCaptor<Importacion> nueva = ArgumentCaptor.forClass(Importacion.class);
    verify(importaciones).crear(nueva.capture());
    assertThat(nueva.getValue().fuente()).isEqualTo(Fuente.MINSA);
    assertThat(nueva.getValue().registrosLeidos()).isEqualTo(2);
    assertThat(nueva.getValue().registrosInvalidos()).isEqualTo(1);
    assertThat(nueva.getValue().errores()).hasSize(1);
    assertThat(nueva.getValue().errores().get(0).fila()).isEqualTo(3);
    assertThat(nueva.getValue().estaPendiente()).isTrue();
    ArgumentCaptor<List<RegistroFuente>> guardados = captorDeLista();
    verify(registros).insertar(any(UUID.class), any(Instant.class), guardados.capture());
    assertThat(guardados.getValue()).hasSize(1);
    verify(consolidar).ejecutar(nueva.getValue().id());
  }

  @SuppressWarnings({"unchecked", "rawtypes"})
  private static ArgumentCaptor<List<RegistroFuente>> captorDeLista() {
    return (ArgumentCaptor) ArgumentCaptor.forClass(List.class);
  }

  @Test
  void siElMotorNoRespondeLaImportacionQuedaPendienteYNoFalla() {
    doThrow(new MotorNoDisponibleException("caído")).when(consolidar).ejecutar(any(UUID.class));

    Importacion resultado =
        importar()
            .ejecutar(
                csv("MINSA-1,42388604,Ana,Torres,Ramos,1985-03-14,F,150101"),
                Optional.of(Fuente.MINSA));

    assertThat(resultado.estaPendiente()).isTrue();
    assertThat(resultado.registrosLeidos()).isEqualTo(1);
    verify(registros).insertar(any(UUID.class), any(Instant.class), any());
  }

  @Test
  void unArchivoInvalidoNoGuardaNada() {
    assertThatThrownBy(() -> importar().ejecutar(new byte[0], Optional.empty()))
        .isInstanceOf(CsvInvalidoException.class);

    verify(importaciones, never()).crear(any());
    verify(registros, never()).insertar(any(), any(), any());
    verify(consolidar, never()).ejecutar(any());
  }

  // ----- ReintentarPendientes

  @Test
  void reintentarConsolidaTodasLasPendientes() {
    UUID a = UUID.randomUUID();
    UUID b = UUID.randomUUID();
    when(importaciones.pendientes()).thenReturn(List.of(a, b));

    int hechas = new ReintentarPendientes(importaciones, consolidar).ejecutar();

    assertThat(hechas).isEqualTo(2);
    verify(consolidar).ejecutar(a);
    verify(consolidar).ejecutar(b);
  }

  @Test
  void reintentarParaEnLaPrimeraSiElMotorSigueCaido() {
    UUID a = UUID.randomUUID();
    UUID b = UUID.randomUUID();
    when(importaciones.pendientes()).thenReturn(List.of(a, b));
    doThrow(new MotorNoDisponibleException("caído")).when(consolidar).ejecutar(a);

    int hechas = new ReintentarPendientes(importaciones, consolidar).ejecutar();

    assertThat(hechas).isZero();
    verify(consolidar, never()).ejecutar(b);
  }

  @Test
  void unaImportacionQueFallaNoImpideConsolidarLasDemas() {
    UUID mala = UUID.randomUUID();
    UUID buena = UUID.randomUUID();
    when(importaciones.pendientes()).thenReturn(List.of(mala, buena));
    doThrow(new IllegalStateException("fallo")).when(consolidar).ejecutar(mala);

    int hechas = new ReintentarPendientes(importaciones, consolidar).ejecutar();

    assertThat(hechas).isEqualTo(1);
    verify(consolidar, times(1)).ejecutar(buena);
  }

  // ----- ConsultarCiudadanos

  @Test
  void unCiudadanoSeDevuelveConSuLinaje() {
    Ciudadano ana = new Ciudadano(UUID.randomUUID(), "42388604", "ANA", "TORRES", null, null, null);
    CiudadanoGuardado guardado = new CiudadanoGuardado(ana, AHORA);
    RegistroGuardado fila =
        new RegistroGuardado(
            UUID.randomUUID(),
            UUID.randomUUID(),
            ana.id(),
            AHORA,
            new RegistroFuente(
                Fuente.MINSA,
                "MINSA-1",
                "42388604",
                "ANA",
                "TORRES",
                null,
                LocalDate.of(1985, 3, 14),
                null,
                null,
                Map.of(),
                Set.of()));
    when(ciudadanos.buscar(ana.id())).thenReturn(Optional.of(guardado));
    when(ciudadanos.buscarPorDni("42388604")).thenReturn(Optional.of(guardado));
    when(registros.deCiudadano(ana.id())).thenReturn(List.of(fila));
    ConsultarCiudadanos consulta = new ConsultarCiudadanos(ciudadanos, registros);

    CiudadanoConLinaje porId = consulta.porId(ana.id());
    CiudadanoConLinaje porDni = consulta.porDni("42388604");

    assertThat(porId.ciudadano()).isEqualTo(guardado);
    assertThat(porId.fuentes()).containsExactly(fila);
    assertThat(porDni).isEqualTo(porId);
  }

  @Test
  void unCiudadanoQueNoExisteNoSeEncuentra() {
    when(ciudadanos.buscar(any())).thenReturn(Optional.empty());
    when(ciudadanos.buscarPorDni(any())).thenReturn(Optional.empty());
    ConsultarCiudadanos consulta = new ConsultarCiudadanos(ciudadanos, registros);

    assertThatThrownBy(() -> consulta.porId(UUID.randomUUID()))
        .isInstanceOf(NoEncontradoException.class)
        .hasMessageContaining("identificador");
    assertThatThrownBy(() -> consulta.porDni("42388604"))
        .isInstanceOf(NoEncontradoException.class)
        .hasMessageNotContaining("42388604");
  }

  // ----- ListarProductores y ConsultarCalidad

  @Test
  void listarNormalizaElCultivoYLasRegionesAntesDeBuscar() {
    ProductoresRepositorio productores = mock(ProductoresRepositorio.class);
    PaginaProductores pagina = new PaginaProductores(List.of(), 0, 2, 25);
    when(productores.buscar("maiz", List.of("APURIMAC", "PUNO"), 2, 25)).thenReturn(pagina);

    assertThat(new ListarProductores(productores).ejecutar("Maíz", "Apurímac, puno", 2, 25))
        .isSameAs(pagina);
  }

  @Test
  void listarSinFiltrosNoFiltra() {
    ProductoresRepositorio productores = mock(ProductoresRepositorio.class);
    PaginaProductores pagina = new PaginaProductores(List.of(), 0, 1, 50);
    when(productores.buscar(null, List.of(), 1, 50)).thenReturn(pagina);
    ListarProductores listar = new ListarProductores(productores);

    assertThat(listar.ejecutar(null, null, 1, 50)).isSameAs(pagina);
    assertThat(listar.ejecutar("  ", "", 1, 50)).isSameAs(pagina);
  }

  @Test
  void elReporteDeCalidadSeGeneraConLaHoraDelReloj() {
    CalidadRepositorio calidad = mock(CalidadRepositorio.class);
    ReporteCalidad reporte =
        new ReporteCalidad(AHORA, 0, 0, 0, 0, Map.of(), 0, Map.of(), List.of(), 0);
    when(calidad.generar(AHORA)).thenReturn(reporte);

    assertThat(new ConsultarCalidad(calidad, RELOJ).ejecutar()).isSameAs(reporte);
  }
}
