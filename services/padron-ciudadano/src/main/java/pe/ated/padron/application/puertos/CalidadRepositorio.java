package pe.ated.padron.application.puertos;

import java.time.Instant;
import pe.ated.padron.domain.ReporteCalidad;

/** Estadísticas de calidad calculadas sobre lo guardado. */
public interface CalidadRepositorio {

  ReporteCalidad generar(Instant ahora);
}
