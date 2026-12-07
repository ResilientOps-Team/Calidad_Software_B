package pe.ated.padron;

import io.micrometer.core.instrument.MeterRegistry;
import java.time.Clock;
import java.time.Duration;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.scheduling.annotation.EnableScheduling;
import org.springframework.scheduling.annotation.Scheduled;
import pe.ated.padron.application.ConsolidarImportacion;
import pe.ated.padron.application.ConsultarCalidad;
import pe.ated.padron.application.ConsultarCiudadanos;
import pe.ated.padron.application.ConsultarImportacion;
import pe.ated.padron.application.ImportarFuente;
import pe.ated.padron.application.ListarProductores;
import pe.ated.padron.application.ReintentarPendientes;
import pe.ated.padron.application.fuentes.CatalogoUbigeo;
import pe.ated.padron.application.fuentes.LectorFuentes;
import pe.ated.padron.application.puertos.CalidadRepositorio;
import pe.ated.padron.application.puertos.CiudadanosRepositorio;
import pe.ated.padron.application.puertos.ImportacionesRepositorio;
import pe.ated.padron.application.puertos.MetricasImportacion;
import pe.ated.padron.application.puertos.ProductoresRepositorio;
import pe.ated.padron.application.puertos.RegistrosRepositorio;
import pe.ated.padron.application.puertos.UnidadDeTrabajo;
import pe.ated.padron.domain.MotorCoincidencias;
import pe.ated.padron.domain.PoliticaFusion;
import pe.ated.padron.infra.MotorHttp;
import pe.ated.padron.infra.SliImportacion;

/**
 * Une las capas: crea los casos de uso con sus puertos y el cliente del motor. Es lo único que
 * conoce a la vez {@code application} e {@code infra}.
 */
@Configuration(proxyBeanMethods = false)
@EnableScheduling
public class Cableado {

  /** Registros por llamada al motor: con 1 000 responde muy por debajo del timeout de 2 s. */
  static final int LOTE_PARA_EL_MOTOR = 1_000;

  @Bean
  public Clock reloj() {
    return Clock.systemUTC();
  }

  /** SLI de duración de importación (PAD-23); se expone en {@code GET /metrics}. */
  @Bean
  public MetricasImportacion metricasImportacion(MeterRegistry registro) {
    return new SliImportacion(registro);
  }

  @Bean
  public MotorCoincidencias motor(
      @Value("${ated.motor.url:http://motor-coincidencias:8082}") String url,
      @Value("${ated.motor.timeout:2s}") Duration timeout) {
    return new MotorHttp(url, timeout);
  }

  @Bean
  public LectorFuentes lectorFuentes(Clock reloj) {
    return new LectorFuentes(CatalogoUbigeo.cargar(), reloj);
  }

  @Bean
  public ConsolidarImportacion consolidarImportacion(
      ImportacionesRepositorio importaciones,
      RegistrosRepositorio registros,
      CiudadanosRepositorio ciudadanos,
      ProductoresRepositorio productores,
      UnidadDeTrabajo unidad,
      MotorCoincidencias motor,
      Clock reloj) {
    return new ConsolidarImportacion(
        importaciones,
        registros,
        ciudadanos,
        productores,
        unidad,
        new PoliticaFusion(motor, LOTE_PARA_EL_MOTOR),
        reloj);
  }

  @Bean
  public ImportarFuente importarFuente(
      LectorFuentes lector,
      ImportacionesRepositorio importaciones,
      RegistrosRepositorio registros,
      UnidadDeTrabajo unidad,
      ConsolidarImportacion consolidar,
      Clock reloj,
      MetricasImportacion metricas) {
    return new ImportarFuente(lector, importaciones, registros, unidad, consolidar, reloj, metricas);
  }

  @Bean
  public ReintentarPendientes reintentarPendientes(
      ImportacionesRepositorio importaciones, ConsolidarImportacion consolidar) {
    return new ReintentarPendientes(importaciones, consolidar);
  }

  @Bean
  public ConsultarImportacion consultarImportacion(ImportacionesRepositorio importaciones) {
    return new ConsultarImportacion(importaciones);
  }

  @Bean
  public ConsultarCiudadanos consultarCiudadanos(
      CiudadanosRepositorio ciudadanos, RegistrosRepositorio registros) {
    return new ConsultarCiudadanos(ciudadanos, registros);
  }

  @Bean
  public ListarProductores listarProductores(ProductoresRepositorio productores) {
    return new ListarProductores(productores);
  }

  @Bean
  public ConsultarCalidad consultarCalidad(CalidadRepositorio calidad, Clock reloj) {
    return new ConsultarCalidad(calidad, reloj);
  }

  /** Cada 30 s busca importaciones pendientes y las consolida si el motor ya respondió. */
  @Bean
  public TareaDeReintento tareaDeReintento(ReintentarPendientes reintentar) {
    return new TareaDeReintento(reintentar);
  }

  /** La tarea programada; separada para que las pruebas puedan crear el contexto sin ella. */
  public static final class TareaDeReintento {

    private final ReintentarPendientes reintentar;

    TareaDeReintento(ReintentarPendientes reintentar) {
      this.reintentar = reintentar;
    }

    @Scheduled(
        initialDelayString = "${ated.reintento.inicial:30s}",
        fixedDelayString = "${ated.reintento.cada:30s}")
    public void ejecutar() {
      reintentar.ejecutar();
    }
  }
}
