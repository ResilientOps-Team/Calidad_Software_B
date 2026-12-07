package pe.ated.chasis.log;

import ch.qos.logback.classic.Level;
import ch.qos.logback.classic.spi.ILoggingEvent;
import ch.qos.logback.classic.spi.IThrowableProxy;
import ch.qos.logback.core.LayoutBase;
import java.time.Instant;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import pe.ated.chasis.config.IdentidadServicio;
import pe.ated.chasis.traza.Traza;

/**
 * Escribe cada evento como una línea JSON con los siete campos del estándar de logs del chasis:
 * {@code timestamp}, {@code level}, {@code service}, {@code version}, {@code node},
 * {@code trace_id} y {@code message}.
 *
 * <p>El {@code trace_id} sale del MDC (lo pone {@code PeticionFiltro}); fuera de una petición
 * (arranque, tareas propias) se genera uno nuevo, igual que la librería de Python. De una excepción
 * solo se escribe su tipo: su texto puede traer datos de la petición, y el estándar prohíbe datos
 * personales en {@code message}.
 */
public class JsonLayout extends LayoutBase<ILoggingEvent> {

  private static final DateTimeFormatter FORMATO_FECHA =
      DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH:mm:ss.SSS'Z'").withZone(ZoneOffset.UTC);
  private static final char[] HEX = "0123456789abcdef".toCharArray();

  private IdentidadServicio identidad;

  /** Fija la identidad a mano (pruebas); si no se llama, se lee del entorno al iniciar. */
  public void setIdentidad(IdentidadServicio identidad) {
    this.identidad = identidad;
  }

  @Override
  public void start() {
    if (identidad == null) {
      identidad = IdentidadServicio.cargar();
    }
    super.start();
  }

  @Override
  public String doLayout(ILoggingEvent evento) {
    IdentidadServicio quien = identidad == null ? IdentidadServicio.cargar() : identidad;
    StringBuilder linea = new StringBuilder(256);
    linea.append("{\"timestamp\":\"");
    linea.append(FORMATO_FECHA.format(Instant.ofEpochMilli(evento.getTimeStamp())));
    linea.append("\",\"level\":\"").append(nivel(evento.getLevel())).append('"');
    campo(linea, "service", quien.servicio());
    campo(linea, "version", quien.version());
    campo(linea, "node", quien.nodo());
    campo(linea, "trace_id", traceId(evento));
    campo(linea, "message", mensaje(evento));
    return linea.append("}\n").toString();
  }

  private static String nivel(Level nivel) {
    return switch (nivel.toInt()) {
      case Level.ERROR_INT -> "ERROR";
      case Level.WARN_INT -> "WARN";
      case Level.INFO_INT -> "INFO";
      default -> "DEBUG";
    };
  }

  private static String traceId(ILoggingEvent evento) {
    String delMdc = evento.getMDCPropertyMap().get(Traza.CLAVE_MDC);
    return delMdc == null || delMdc.isBlank() ? Traza.nuevoTraceId() : delMdc;
  }

  private static String mensaje(ILoggingEvent evento) {
    String texto = evento.getFormattedMessage();
    IThrowableProxy excepcion = evento.getThrowableProxy();
    if (excepcion == null) {
      return texto;
    }
    String clase = excepcion.getClassName();
    return texto + " (" + clase.substring(clase.lastIndexOf('.') + 1) + ")";
  }

  private static void campo(StringBuilder linea, String nombre, String valor) {
    linea.append(",\"").append(nombre).append("\":\"");
    escapar(linea, valor);
    linea.append('"');
  }

  /** Escapa como JSON y deja todo en ASCII, para que ninguna consola falle por la codificación. */
  static void escapar(StringBuilder salida, String texto) {
    for (int i = 0; i < texto.length(); i++) {
      char c = texto.charAt(i);
      switch (c) {
        case '"' -> salida.append("\\\"");
        case '\\' -> salida.append("\\\\");
        case '\n' -> salida.append("\\n");
        case '\r' -> salida.append("\\r");
        case '\t' -> salida.append("\\t");
        default -> {
          if (c < 0x20 || c > 0x7e) {
            salida.append("\\u");
            salida.append(HEX[(c >> 12) & 0xf]).append(HEX[(c >> 8) & 0xf]);
            salida.append(HEX[(c >> 4) & 0xf]).append(HEX[c & 0xf]);
          } else {
            salida.append(c);
          }
        }
      }
    }
  }
}
