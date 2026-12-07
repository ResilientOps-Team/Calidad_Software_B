package pe.ated.padron.domain;

import java.time.Instant;
import java.util.List;
import java.util.Map;

/**
 * Qué tan buenos son los datos del padrón.
 *
 * @param registrosImportados registros de fuente guardados, de todas las importaciones
 * @param ciudadanosUnicos personas distintas después de consolidar
 * @param duplicados registros consolidados que no crearon una persona nueva
 * @param inconsistenciasTotal registros con al menos una inconsistencia
 * @param inconsistenciasPorTipo cantidad de registros por tipo de inconsistencia
 * @param completitud porcentaje de campos de identidad con valor, promedio de todos los registros
 * @param completitudPorCampo porcentaje de registros con valor, por campo
 * @param importacionesPendientes importaciones a la espera de que el motor responda
 */
public record ReporteCalidad(
    Instant generadoEn,
    long registrosImportados,
    long ciudadanosUnicos,
    long duplicados,
    long inconsistenciasTotal,
    Map<String, Long> inconsistenciasPorTipo,
    double completitud,
    Map<String, Double> completitudPorCampo,
    List<PorFuente> porFuente,
    long importacionesPendientes) {

  public ReporteCalidad {
    inconsistenciasPorTipo = Map.copyOf(inconsistenciasPorTipo);
    completitudPorCampo = Map.copyOf(completitudPorCampo);
    porFuente = List.copyOf(porFuente);
  }

  /** Registros y completitud de una fuente. */
  public record PorFuente(Fuente fuente, long registros, double completitud) {}
}
