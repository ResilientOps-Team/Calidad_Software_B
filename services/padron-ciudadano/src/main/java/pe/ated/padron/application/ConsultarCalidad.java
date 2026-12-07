package pe.ated.padron.application;

import java.time.Clock;
import pe.ated.padron.application.puertos.CalidadRepositorio;
import pe.ated.padron.domain.ReporteCalidad;

/** El reporte de calidad de datos del padrón, calculado en el momento de pedirlo. */
public final class ConsultarCalidad {

  private final CalidadRepositorio calidad;
  private final Clock reloj;

  public ConsultarCalidad(CalidadRepositorio calidad, Clock reloj) {
    this.calidad = calidad;
    this.reloj = reloj;
  }

  public ReporteCalidad ejecutar() {
    return calidad.generar(reloj.instant());
  }
}
