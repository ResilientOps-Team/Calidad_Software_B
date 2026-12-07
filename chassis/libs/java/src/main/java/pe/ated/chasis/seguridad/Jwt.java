package pe.ated.chasis.seguridad;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.time.Instant;
import java.util.Base64;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/**
 * Validación de los JWT HS256 que emite {@code emisor-tokens} (estándar de seguridad del chasis).
 *
 * <p>Se acepta solo {@code alg} = HS256 (nunca {@code none}), con firma correcta, el emisor
 * esperado, un {@code exp} entero que aún no pasó, un {@code rol} conocido y un {@code sub} no
 * vacío. El secreto viene de {@code ATED_JWT_SECRET}; no hay ningún valor por defecto en el código.
 */
public final class Jwt {

  private static final String ALGORITMO = "HS256";
  private static final String HMAC = "HmacSHA256";

  private final ObjectMapper mapper;
  private final byte[] secreto;
  private final String emisor;

  public Jwt(ObjectMapper mapper, String secreto, String emisor) {
    this.mapper = mapper;
    this.secreto = secreto.getBytes(StandardCharsets.UTF_8);
    this.emisor = emisor;
  }

  /** El token no se puede aceptar; el mensaje explica por qué, sin repetir lo que envió el cliente. */
  public static class TokenInvalido extends Exception {
    private static final long serialVersionUID = 1L;

    public TokenInvalido(String motivo) {
      super(motivo);
    }
  }

  /** Valida el token y devuelve quién es; lanza {@link TokenInvalido} si no se acepta. */
  public Identidad verificar(String token, Instant ahora) throws TokenInvalido {
    String[] partes = token.split("\\.", -1);
    if (partes.length != 3) {
      throw new TokenInvalido("El token no tiene el formato de un JWT");
    }
    JsonNode cabecera = leer(partes[0]);
    if (!ALGORITMO.equals(cabecera.path("alg").asText())) {
      throw new TokenInvalido("Algoritmo no permitido");
    }
    byte[] firmaRecibida = decodificar(partes[2]);
    byte[] firmaEsperada = firmar(partes[0] + "." + partes[1]);
    if (!MessageDigest.isEqual(firmaRecibida, firmaEsperada)) {
      throw new TokenInvalido("Firma inválida");
    }
    return identidad(leer(partes[1]), ahora);
  }

  private Identidad identidad(JsonNode carga, Instant ahora) throws TokenInvalido {
    if (!emisor.equals(carga.path("iss").asText())) {
      throw new TokenInvalido("Emisor no permitido");
    }
    JsonNode exp = carga.path("exp");
    if (!exp.isIntegralNumber() || exp.asLong() <= ahora.getEpochSecond()) {
      throw new TokenInvalido("El token expiró");
    }
    Rol rol =
        Rol.deValor(carga.path("rol").asText())
            .orElseThrow(() -> new TokenInvalido("Rol no permitido"));
    String usuario = carga.path("sub").asText();
    if (usuario.isBlank()) {
      throw new TokenInvalido("El token no identifica al usuario");
    }
    return new Identidad(usuario, rol);
  }

  private JsonNode leer(String segmento) throws TokenInvalido {
    try {
      JsonNode nodo = mapper.readTree(decodificar(segmento));
      if (nodo == null || !nodo.isObject()) {
        throw new TokenInvalido("El token no tiene el formato de un JWT");
      }
      return nodo;
    } catch (IOException e) {
      throw new TokenInvalido("El token no tiene el formato de un JWT");
    }
  }

  private static byte[] decodificar(String segmento) throws TokenInvalido {
    try {
      return Base64.getUrlDecoder().decode(segmento);
    } catch (IllegalArgumentException e) {
      throw new TokenInvalido("El token no tiene el formato de un JWT");
    }
  }

  private byte[] firmar(String contenido) {
    try {
      Mac mac = Mac.getInstance(HMAC);
      mac.init(new SecretKeySpec(secreto, HMAC));
      return mac.doFinal(contenido.getBytes(StandardCharsets.US_ASCII));
    } catch (GeneralSecurityException e) {
      throw new IllegalStateException("HmacSHA256 no está disponible en esta JVM", e);
    }
  }
}
