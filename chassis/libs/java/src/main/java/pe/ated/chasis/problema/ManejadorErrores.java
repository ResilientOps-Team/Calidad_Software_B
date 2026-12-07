package pe.ated.chasis.problema;

import java.util.List;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.ProblemDetail;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.context.request.RequestAttributes;
import org.springframework.web.context.request.WebRequest;
import org.springframework.web.servlet.mvc.method.annotation.ResponseEntityExceptionHandler;
import pe.ated.chasis.traza.Traza;

/**
 * Convierte todos los errores de la API en <em>Problem Details</em> (RFC 9457), con el
 * {@code trace_id} de la petición (estándar de errores del chasis). Una ruta inexistente responde
 * 404 en este formato.
 *
 * <p>Un error inesperado responde 500 sin detalles internos: el texto de la excepción puede traer
 * datos de la petición. En el log solo queda el tipo de la excepción.
 */
@RestControllerAdvice
public class ManejadorErrores extends ResponseEntityExceptionHandler {

  private static final Logger LOG = LoggerFactory.getLogger(ManejadorErrores.class);

  /** Errores que el propio servicio decide responder. */
  @ExceptionHandler(ProblemaException.class)
  public ResponseEntity<Object> manejarProblema(ProblemaException ex, WebRequest peticion) {
    HttpStatusCode estado = HttpStatusCode.valueOf(ex.estado());
    ProblemDetail problema = ProblemDetail.forStatusAndDetail(estado, ex.getMessage());
    if (!ex.errores().isEmpty()) {
      List<Map<String, String>> errores =
          ex.errores().stream()
              .map(e -> Map.of("pointer", e.pointer(), "detail", e.detail()))
              .toList();
      problema.setProperty("errors", errores);
    }
    return handleExceptionInternal(ex, problema, new HttpHeaders(), estado, peticion);
  }

  /** Cualquier otro error: 500 sin filtrar detalles internos. */
  @ExceptionHandler(Exception.class)
  public ResponseEntity<Object> manejarInesperado(Exception ex, WebRequest peticion) {
    LOG.error("error no controlado: {}", ex.getClass().getName());
    ProblemDetail problema =
        ProblemDetail.forStatusAndDetail(
            HttpStatus.INTERNAL_SERVER_ERROR, "Error interno del servicio.");
    return handleExceptionInternal(
        ex, problema, new HttpHeaders(), HttpStatus.INTERNAL_SERVER_ERROR, peticion);
  }

  @Override
  protected ResponseEntity<Object> handleExceptionInternal(
      Exception ex,
      Object cuerpo,
      HttpHeaders cabeceras,
      HttpStatusCode estado,
      WebRequest peticion) {
    ResponseEntity<Object> respuesta =
        super.handleExceptionInternal(ex, cuerpo, cabeceras, estado, peticion);
    if (respuesta != null && respuesta.getBody() instanceof ProblemDetail problema) {
      problema.setProperty("trace_id", traceId(peticion));
    }
    return respuesta;
  }

  private static String traceId(WebRequest peticion) {
    Object vigente = peticion.getAttribute(Traza.ATRIBUTO, RequestAttributes.SCOPE_REQUEST);
    return vigente instanceof Traza traza ? traza.traceId() : Traza.nuevoTraceId();
  }
}
