package pe.ated.chasis.metricas;

import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import java.time.Duration;
import java.util.concurrent.TimeUnit;

/**
 * Las dos métricas mínimas del estándar de métricas del chasis:
 * {@code http_requests_total} y el histograma {@code http_request_duration_seconds}, con las
 * etiquetas {@code route} y {@code status} (la etiqueta {@code service} la agrega el registro).
 *
 * <p>Los límites del histograma incluyen 0,3 s (el SLO de p95) y 2 s (el timeout entre servicios).
 */
public final class MetricasHttp {

  /** Valor de {@code route} cuando la petición no coincide con ninguna ruta (404). */
  public static final String RUTA_DESCONOCIDA = "desconocida";

  private static final Duration[] LIMITES = {
    Duration.ofMillis(5),
    Duration.ofMillis(10),
    Duration.ofMillis(25),
    Duration.ofMillis(50),
    Duration.ofMillis(100),
    Duration.ofMillis(250),
    Duration.ofMillis(300),
    Duration.ofMillis(500),
    Duration.ofSeconds(1),
    Duration.ofSeconds(2),
    Duration.ofSeconds(5)
  };

  private final MeterRegistry registro;

  public MetricasHttp(MeterRegistry registro) {
    this.registro = registro;
  }

  /**
   * Registra una petición atendida.
   *
   * @param ruta plantilla de la ruta ({@code /api/v1/ciudadanos/{id}}), nunca la URL con el id real
   */
  public void registrar(String ruta, int estado, long nanosegundos) {
    String codigo = Integer.toString(estado);
    registro.counter("http.requests", "route", ruta, "status", codigo).increment();
    Timer.builder("http.request.duration")
        .tags("route", ruta, "status", codigo)
        .serviceLevelObjectives(LIMITES)
        .register(registro)
        .record(nanosegundos, TimeUnit.NANOSECONDS);
  }
}
