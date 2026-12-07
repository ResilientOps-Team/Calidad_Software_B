package pe.ated.chasis.traza;

import java.security.SecureRandom;
import java.util.HexFormat;
import java.util.Optional;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Contexto de traza W3C ({@code traceparent}), según el estándar de trazabilidad del chasis.
 *
 * <p>Si la petición trae un {@code traceparent} válido se respeta; si falta o es inválido se genera
 * uno nuevo, sin responder con error (W3C Trace Context).
 *
 * @param traceId 32 caracteres hexadecimales en minúscula; es el {@code trace_id} de los logs
 * @param parentId 16 caracteres hexadecimales que identifican el tramo que llama
 * @param flags 2 caracteres hexadecimales
 */
public record Traza(String traceId, String parentId, String flags) {

  /** Nombre de la cabecera HTTP. */
  public static final String CABECERA = "traceparent";

  /** Clave del MDC de los logs. */
  public static final String CLAVE_MDC = "trace_id";

  /** Atributo de la petición donde se guarda la traza vigente. */
  public static final String ATRIBUTO = Traza.class.getName() + ".vigente";

  private static final Pattern FORMATO =
      Pattern.compile("^([0-9a-f]{2})-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})(-.*)?$");
  private static final String VERSION_ACTUAL = "00";
  private static final String VERSION_PROHIBIDA = "ff";
  private static final String FLAGS_MUESTREADA = "01";
  private static final SecureRandom ALEATORIO = new SecureRandom();

  /** Interpreta una cabecera {@code traceparent}; vacío si no es válida. */
  public static Optional<Traza> analizar(String encabezado) {
    if (encabezado == null) {
      return Optional.empty();
    }
    Matcher m = FORMATO.matcher(encabezado.strip());
    if (!m.matches()) {
      return Optional.empty();
    }
    String version = m.group(1);
    boolean sobrante = m.group(5) != null;
    if (VERSION_PROHIBIDA.equals(version) || (VERSION_ACTUAL.equals(version) && sobrante)) {
      return Optional.empty();
    }
    if (soloCeros(m.group(2)) || soloCeros(m.group(3))) {
      return Optional.empty();
    }
    return Optional.of(new Traza(m.group(2), m.group(3), m.group(4)));
  }

  /** Genera una traza nueva. */
  public static Traza nueva() {
    return new Traza(identificador(16), identificador(8), FLAGS_MUESTREADA);
  }

  /** Genera un {@code trace_id} nuevo, para logs que no pertenecen a ninguna petición. */
  public static String nuevoTraceId() {
    return identificador(16);
  }

  /** La misma traza con un tramo nuevo: es lo que se envía en una llamada saliente. */
  public Traza hijo() {
    return new Traza(traceId, identificador(8), flags);
  }

  /** Valor de la cabecera {@code traceparent}. */
  public String encabezado() {
    return VERSION_ACTUAL + "-" + traceId + "-" + parentId + "-" + flags;
  }

  private static boolean soloCeros(String hexadecimal) {
    return hexadecimal.chars().allMatch(c -> c == '0');
  }

  private static String identificador(int bytes) {
    byte[] datos = new byte[bytes];
    String hexadecimal;
    do {
      ALEATORIO.nextBytes(datos);
      hexadecimal = HexFormat.of().formatHex(datos);
    } while (soloCeros(hexadecimal));
    return hexadecimal;
  }
}
