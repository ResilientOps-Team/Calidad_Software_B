package pe.ated.padron.infra;

import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import java.time.Duration;
import java.util.concurrent.TimeUnit;
import pe.ated.padron.application.puertos.MetricasImportacion;

/**
 * SLI de duración de una importación (PAD-23): histograma Prometheus
 * {@code padron_importacion_duration_seconds} con etiqueta {@code resultado}.
 *
 * <p>Los límites incluyen 0,3 s (SLO de latencia de las APIs) y varios minutos para lotes grandes.
 */
public final class SliImportacion implements MetricasImportacion {

  private static final Duration[] LIMITES = {
    Duration.ofMillis(50),
    Duration.ofMillis(100),
    Duration.ofMillis(250),
    Duration.ofMillis(300),
    Duration.ofMillis(500),
    Duration.ofSeconds(1),
    Duration.ofSeconds(2),
    Duration.ofSeconds(5),
    Duration.ofSeconds(15),
    Duration.ofSeconds(60),
    Duration.ofMinutes(5)
  };

  private final MeterRegistry registro;

  public SliImportacion(MeterRegistry registro) {
    this.registro = registro;
  }

  @Override
  public void registrar(long nanosegundos, String resultado) {
    Timer.builder("padron.importacion.duration")
        .description("Duración de una importación CSV del padrón.")
        .tags("resultado", resultado)
        .serviceLevelObjectives(LIMITES)
        .register(registro)
        .record(nanosegundos, TimeUnit.NANOSECONDS);
  }
}
