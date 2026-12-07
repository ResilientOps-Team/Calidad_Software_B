package pe.ated.padron.application;

import java.time.Clock;
import java.time.Instant;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import pe.ated.padron.application.fuentes.CsvInvalidoException;
import pe.ated.padron.application.fuentes.LectorFuentes;
import pe.ated.padron.application.fuentes.ResultadoParseo;
import pe.ated.padron.application.puertos.ImportacionesRepositorio;
import pe.ated.padron.application.puertos.MetricasImportacion;
import pe.ated.padron.application.puertos.RegistrosRepositorio;
import pe.ated.padron.application.puertos.UnidadDeTrabajo;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Importacion;
import pe.ated.padron.domain.Importacion.ErrorFila;
import pe.ated.padron.domain.MotorNoDisponibleException;

/**
 * Importa un CSV: lo lee, guarda la importación con todos sus registros y los consolida en
 * personas.
 *
 * <p>Lo leído se guarda antes de consolidar, en su propia transacción. Así, si el motor de
 * coincidencias no responde, no se pierde nada: la importación queda {@code pendiente} y
 * {@link ReintentarPendientes} la consolida cuando el motor vuelva.
 */
public final class ImportarFuente {

  private static final Logger LOG = LoggerFactory.getLogger(ImportarFuente.class);

  private final LectorFuentes lector;
  private final ImportacionesRepositorio importaciones;
  private final RegistrosRepositorio registros;
  private final UnidadDeTrabajo unidad;
  private final ConsolidarImportacion consolidar;
  private final Clock reloj;
  private final MetricasImportacion metricas;

  public ImportarFuente(
      LectorFuentes lector,
      ImportacionesRepositorio importaciones,
      RegistrosRepositorio registros,
      UnidadDeTrabajo unidad,
      ConsolidarImportacion consolidar,
      Clock reloj,
      MetricasImportacion metricas) {
    this.lector = lector;
    this.importaciones = importaciones;
    this.registros = registros;
    this.unidad = unidad;
    this.consolidar = consolidar;
    this.reloj = reloj;
    this.metricas = metricas;
  }

  /**
   * @param fuente la fuente con cuyo formato se lee; si falta, se detecta por las columnas
   * @return la importación: {@code completada}, o {@code pendiente} si el motor no respondió
   * @throws CsvInvalidoException si el archivo entero no sirve (vacío, sin las columnas de la
   *     fuente)
   */
  public Importacion ejecutar(byte[] contenido, Optional<Fuente> fuente) {
    long inicio = System.nanoTime();
    String resultado = "error";
    try {
      Importacion importacion = importar(contenido, fuente);
      resultado = importacion.estaPendiente() ? "pendiente" : "completada";
      return importacion;
    } catch (CsvInvalidoException e) {
      resultado = "invalida";
      throw e;
    } finally {
      metricas.registrar(System.nanoTime() - inicio, resultado);
    }
  }

  private Importacion importar(byte[] contenido, Optional<Fuente> fuente) {
    ResultadoParseo leido = lector.leer(contenido, fuente);
    Instant ahora = reloj.instant();
    List<ErrorFila> errores =
        leido.rechazadas().stream().map(f -> new ErrorFila(f.fila(), f.detalle())).toList();
    Importacion nueva =
        Importacion.nueva(
            UUID.randomUUID(),
            leido.fuente(),
            leido.filasLeidas(),
            leido.rechazadas().size(),
            errores,
            ahora);

    unidad.ejecutar(
        () -> {
          importaciones.crear(nueva);
          registros.insertar(nueva.id(), ahora, leido.registros());
          return nueva;
        });

    try {
      return consolidar.ejecutar(nueva.id());
    } catch (MotorNoDisponibleException e) {
      LOG.warn("el motor de coincidencias no responde: la importación {} queda pendiente", nueva.id());
      return nueva;
    }
  }
}
