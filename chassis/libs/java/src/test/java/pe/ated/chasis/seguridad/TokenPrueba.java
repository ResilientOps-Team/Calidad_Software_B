package pe.ated.chasis.seguridad;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Base64;
import java.util.LinkedHashMap;
import java.util.Map;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/** Emite JWT HS256 de prueba con el mismo formato que {@code emisor-tokens}. */
public final class TokenPrueba {

  /** Secreto solo para pruebas. */
  public static final String SECRETO = "secreto-solo-para-pruebas";

  public static final String EMISOR = "ated-dev";

  private static final ObjectMapper MAPPER = new ObjectMapper();

  private TokenPrueba() {}

  public static String valido(String usuario, String rol) {
    return firmar(SECRETO, Map.of("alg", "HS256", "typ", "JWT"), carga(usuario, rol, 3600));
  }

  public static Map<String, Object> carga(String usuario, String rol, long segundosDeVida) {
    long ahora = Instant.now().getEpochSecond();
    Map<String, Object> carga = new LinkedHashMap<>();
    carga.put("iss", EMISOR);
    carga.put("sub", usuario);
    carga.put("rol", rol);
    carga.put("iat", ahora);
    carga.put("exp", ahora + segundosDeVida);
    return carga;
  }

  public static String firmar(String secreto, Map<String, Object> cabecera, Map<String, Object> carga) {
    try {
      String contenido = codificar(MAPPER.writeValueAsBytes(cabecera)) + "." + codificar(MAPPER.writeValueAsBytes(carga));
      Mac mac = Mac.getInstance("HmacSHA256");
      mac.init(new SecretKeySpec(secreto.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
      return contenido + "." + codificar(mac.doFinal(contenido.getBytes(StandardCharsets.US_ASCII)));
    } catch (Exception e) {
      throw new IllegalStateException(e);
    }
  }

  public static String codificar(byte[] datos) {
    return Base64.getUrlEncoder().withoutPadding().encodeToString(datos);
  }
}
