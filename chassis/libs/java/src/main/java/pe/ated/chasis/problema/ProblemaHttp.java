package pe.ated.chasis.problema;

import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;
import org.springframework.http.HttpStatus;

/**
 * Escribe una respuesta <em>Problem Details</em> (RFC 9457) directamente, para los errores que
 * ocurren en un filtro y no llegan al {@link ManejadorErrores} (por ejemplo, el 401 del JWT).
 */
public final class ProblemaHttp {

  /** Tipo de contenido de las respuestas de error. */
  public static final String TIPO_CONTENIDO = "application/problem+json";

  private ProblemaHttp() {}

  /** Escribe el problema en la respuesta con los cinco campos del estándar. */
  public static void escribir(
      HttpServletResponse respuesta,
      ObjectMapper mapper,
      int estado,
      String detalle,
      String traceId)
      throws IOException {
    Map<String, Object> cuerpo = new LinkedHashMap<>();
    cuerpo.put("type", "about:blank");
    cuerpo.put("title", titulo(estado));
    cuerpo.put("status", estado);
    cuerpo.put("detail", detalle);
    cuerpo.put("trace_id", traceId);
    respuesta.setStatus(estado);
    respuesta.setContentType(TIPO_CONTENIDO);
    respuesta.setCharacterEncoding(StandardCharsets.UTF_8.name());
    mapper.writeValue(respuesta.getOutputStream(), cuerpo);
  }

  /** Frase estándar del código HTTP, que es el {@code title} cuando {@code type} es about:blank. */
  public static String titulo(int estado) {
    HttpStatus conocido = HttpStatus.resolve(estado);
    return conocido == null ? "Error" : conocido.getReasonPhrase();
  }
}
