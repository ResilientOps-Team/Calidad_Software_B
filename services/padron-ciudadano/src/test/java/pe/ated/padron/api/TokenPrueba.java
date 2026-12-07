package pe.ated.padron.api;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Base64;
import java.util.LinkedHashMap;
import java.util.Map;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/** Emite JWT HS256 con el mismo formato que {@code emisor-tokens}, para las pruebas de la API. */
final class TokenPrueba {

  private static final ObjectMapper JSON = new ObjectMapper();

  private TokenPrueba() {}

  /** Un token de {@code rol} (operador, funcionario o autoridad) que vence en una hora. */
  static String de(String secreto, String rol) {
    long ahora = Instant.now().getEpochSecond();
    Map<String, Object> carga = new LinkedHashMap<>();
    carga.put("iss", "ated-dev");
    carga.put("sub", "prueba");
    carga.put("rol", rol);
    carga.put("iat", ahora);
    carga.put("exp", ahora + 3600);
    try {
      String contenido =
          codificar(JSON.writeValueAsBytes(Map.of("alg", "HS256", "typ", "JWT")))
              + "."
              + codificar(JSON.writeValueAsBytes(carga));
      Mac mac = Mac.getInstance("HmacSHA256");
      mac.init(new SecretKeySpec(secreto.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
      return contenido + "." + codificar(mac.doFinal(contenido.getBytes(StandardCharsets.US_ASCII)));
    } catch (Exception e) {
      throw new IllegalStateException(e);
    }
  }

  private static String codificar(byte[] datos) {
    return Base64.getUrlEncoder().withoutPadding().encodeToString(datos);
  }
}
