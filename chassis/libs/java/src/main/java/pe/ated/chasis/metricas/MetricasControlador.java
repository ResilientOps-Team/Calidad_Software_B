package pe.ated.chasis.metricas;

import io.micrometer.prometheusmetrics.PrometheusMeterRegistry;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

/** {@code GET /metrics} en formato de texto de Prometheus, sin autenticación. */
@RestController
public class MetricasControlador {

  private final PrometheusMeterRegistry registro;

  public MetricasControlador(PrometheusMeterRegistry registro) {
    this.registro = registro;
  }

  @GetMapping(value = "/metrics", produces = "text/plain;version=0.0.4;charset=utf-8")
  public String metricas() {
    return registro.scrape();
  }
}
