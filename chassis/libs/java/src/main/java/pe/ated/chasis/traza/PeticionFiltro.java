package pe.ated.chasis.traza;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.util.concurrent.TimeUnit;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.web.filter.OncePerRequestFilter;
import org.springframework.web.servlet.HandlerMapping;
import pe.ated.chasis.metricas.MetricasHttp;

/**
 * Filtro más externo: por cada petición fija la traza W3C, la deja en el MDC para los logs, mide la
 * duración y escribe una línea de log sin datos personales (método, ruta con plantilla, código y
 * milisegundos).
 *
 * <p>Sin {@code traceparent} válido en la petición, genera una traza nueva. No exige devolver
 * {@code traceparent} en la respuesta: el {@code trace_id} va en los errores.
 */
public class PeticionFiltro extends OncePerRequestFilter {

  private static final Logger LOG = LoggerFactory.getLogger(PeticionFiltro.class);

  private final MetricasHttp metricas;

  public PeticionFiltro(MetricasHttp metricas) {
    this.metricas = metricas;
  }

  @Override
  protected void doFilterInternal(
      HttpServletRequest peticion, HttpServletResponse respuesta, FilterChain cadena)
      throws ServletException, IOException {
    Traza traza = Traza.analizar(peticion.getHeader(Traza.CABECERA)).orElseGet(Traza::nueva);
    peticion.setAttribute(Traza.ATRIBUTO, traza);
    MDC.put(Traza.CLAVE_MDC, traza.traceId());
    long inicio = System.nanoTime();
    int estado = HttpServletResponse.SC_INTERNAL_SERVER_ERROR;
    try {
      cadena.doFilter(peticion, respuesta);
      estado = respuesta.getStatus();
    } finally {
      long duracion = System.nanoTime() - inicio;
      String ruta = plantilla(peticion);
      metricas.registrar(ruta, estado, duracion);
      registrarAcceso(peticion.getMethod(), ruta, estado, duracion);
      MDC.remove(Traza.CLAVE_MDC);
    }
  }

  private static String plantilla(HttpServletRequest peticion) {
    Object patron = peticion.getAttribute(HandlerMapping.BEST_MATCHING_PATTERN_ATTRIBUTE);
    return patron instanceof String texto ? texto : MetricasHttp.RUTA_DESCONOCIDA;
  }

  private static void registrarAcceso(String metodo, String ruta, int estado, long nanos) {
    long milisegundos = TimeUnit.NANOSECONDS.toMillis(nanos);
    // /health y /metrics los consultan Docker y Prometheus cada pocos segundos: van a DEBUG.
    boolean ruido = "/health".equals(ruta) || "/metrics".equals(ruta);
    if (ruido && !LOG.isDebugEnabled()) {
      return;
    }
    String mensaje = metodo + " " + ruta + " " + estado + " " + milisegundos + " ms";
    if (ruido) {
      LOG.debug(mensaje);
    } else {
      LOG.info(mensaje);
    }
  }
}
