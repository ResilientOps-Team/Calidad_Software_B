package pe.ated.padron.infra;

import static org.assertj.core.api.Assertions.assertThat;

import io.micrometer.prometheusmetrics.PrometheusConfig;
import io.micrometer.prometheusmetrics.PrometheusMeterRegistry;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.Test;

/** El histograma de importación sale en el scrape de Prometheus (PAD-23). */
class SliImportacionTest {

  @Test
  void registraBucketsYEtiquetaDeResultado() {
    PrometheusMeterRegistry registro = new PrometheusMeterRegistry(PrometheusConfig.DEFAULT);
    registro.config().commonTags("service", "padron-ciudadano");
    SliImportacion sli = new SliImportacion(registro);

    sli.registrar(TimeUnit.MILLISECONDS.toNanos(120), "completada");
    sli.registrar(TimeUnit.SECONDS.toNanos(2), "pendiente");

    String texto = registro.scrape();
    assertThat(texto)
        .contains("# TYPE padron_importacion_duration_seconds histogram")
        .contains("resultado=\"completada\"")
        .contains("resultado=\"pendiente\"")
        .contains("service=\"padron-ciudadano\"");
  }
}
