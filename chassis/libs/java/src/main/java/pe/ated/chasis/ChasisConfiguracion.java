package pe.ated.chasis;

import com.fasterxml.jackson.databind.ObjectMapper;
import io.micrometer.prometheusmetrics.PrometheusConfig;
import io.micrometer.prometheusmetrics.PrometheusMeterRegistry;
import java.util.HashMap;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Import;
import org.springframework.core.Ordered;
import org.springframework.core.env.Environment;
import pe.ated.chasis.config.IdentidadServicio;
import pe.ated.chasis.metricas.MetricasControlador;
import pe.ated.chasis.metricas.MetricasHttp;
import pe.ated.chasis.problema.ManejadorErrores;
import pe.ated.chasis.salud.SaludControlador;
import pe.ated.chasis.seguridad.JwtFiltro;
import pe.ated.chasis.traza.PeticionFiltro;

/**
 * Activa el chasis en un servicio Spring Boot con {@code @Import(ChasisConfiguracion.class)}.
 *
 * <p>Registra {@code /health}, {@code /ready}, {@code /metrics}, los errores RFC 9457, el filtro de
 * trazas, métricas y logs, y el filtro de JWT. Configuración, solo por variables de entorno
 * {@code ATED_*}:
 *
 * <ul>
 *   <li>{@code ATED_SERVICE_NAME}, {@code ATED_SERVICE_VERSION}, {@code ATED_NODO}: identidad.
 *   <li>{@code ATED_JWT_SECRET}: secreto HS256 de los JWT. Sin él, la API rechaza todo con 401.
 * </ul>
 */
@Configuration(proxyBeanMethods = false)
@Import({ManejadorErrores.class, SaludControlador.class, MetricasControlador.class})
public class ChasisConfiguracion {

  /** El filtro de trazas va primero para que todo lo demás ya tenga {@code trace_id}. */
  static final int ORDEN_PETICION = Ordered.HIGHEST_PRECEDENCE + 10;

  static final int ORDEN_JWT = Ordered.HIGHEST_PRECEDENCE + 20;

  /**
   * Identidad del servicio. Spring enlaza {@code ATED_SERVICE_NAME}, {@code ATED_NODO} y
   * {@code ATED_SERVICE_VERSION} con las propiedades {@code ated.service.name}, {@code ated.nodo} y
   * {@code ated.service.version}, así que también se pueden fijar en {@code application.properties}
   * o en las pruebas.
   */
  @Bean
  public IdentidadServicio identidadServicio(Environment entorno) {
    Map<String, String> valores = new HashMap<>();
    valores.put("ATED_SERVICE_NAME", entorno.getProperty("ated.service.name"));
    valores.put("ATED_SERVICE_VERSION", entorno.getProperty("ated.service.version"));
    valores.put("ATED_NODO", entorno.getProperty("ated.nodo"));
    return IdentidadServicio.desdeEntorno(valores, IdentidadServicio.versionDelBuild());
  }

  @Bean
  public PrometheusMeterRegistry registroMetricas(IdentidadServicio identidad) {
    PrometheusMeterRegistry registro = new PrometheusMeterRegistry(PrometheusConfig.DEFAULT);
    registro.config().commonTags("service", identidad.servicio());
    return registro;
  }

  @Bean
  public MetricasHttp metricasHttp(PrometheusMeterRegistry registro) {
    return new MetricasHttp(registro);
  }

  @Bean
  public FilterRegistrationBean<PeticionFiltro> peticionFiltro(MetricasHttp metricas) {
    FilterRegistrationBean<PeticionFiltro> registro =
        new FilterRegistrationBean<>(new PeticionFiltro(metricas));
    registro.setOrder(ORDEN_PETICION);
    return registro;
  }

  @Bean
  public FilterRegistrationBean<JwtFiltro> jwtFiltro(
      ObjectMapper mapper,
      @Value("${ated.jwt.secret:}") String secreto,
      @Value("${ated.jwt.emisor:ated-dev}") String emisor,
      @Value("${ated.api.prefijo:/api/}") String prefijo) {
    FilterRegistrationBean<JwtFiltro> registro =
        new FilterRegistrationBean<>(new JwtFiltro(mapper, secreto, emisor, prefijo));
    registro.setOrder(ORDEN_JWT);
    return registro;
  }
}
