package pe.ated.padron.carga;

import static io.gatling.javaapi.core.CoreDsl.global;
import static io.gatling.javaapi.core.CoreDsl.rampUsers;
import static io.gatling.javaapi.core.CoreDsl.scenario;
import static io.gatling.javaapi.http.HttpDsl.http;
import static io.gatling.javaapi.http.HttpDsl.status;

import io.gatling.javaapi.core.ScenarioBuilder;
import io.gatling.javaapi.core.Simulation;
import io.gatling.javaapi.http.HttpProtocolBuilder;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.Instant;
import java.util.Base64;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/**
 * PAD-22 / RNF-PAD-04: 50 usuarios concurrentes contra {@code GET /api/v1/ciudadanos} y {@code GET
 * /api/v1/productores}; falla si el p95 supera 300 ms o si hay más de 1 % de errores.
 *
 * <p>Variables: {@code ATED_PADRON_URL} (por defecto {@code http://localhost:8081}), {@code
 * ATED_JWT_SECRET} (mismo que el servicio).
 */
public class ConsultaPadronSimulation extends Simulation {

  private static final String BASE =
      System.getenv().getOrDefault("ATED_PADRON_URL", "http://localhost:8081");
  private static final String SECRETO =
      System.getenv().getOrDefault("ATED_JWT_SECRET", "secreto-solo-para-pruebas");
  private static final String DNI = System.getenv().getOrDefault("ATED_PADRON_DNI", "42388604");

  private final HttpProtocolBuilder httpProtocol =
      http.baseUrl(BASE)
          .acceptHeader("application/json")
          .authorizationHeader("Bearer " + jwt(SECRETO, "funcionario"));

  private final ScenarioBuilder consulta =
      scenario("Consultas del padrón")
          .exec(
              http("GET /api/v1/ciudadanos?dni=")
                  .get("/api/v1/ciudadanos?dni=" + DNI)
                  .check(status().in(200, 404)))
          .pause(Duration.ofMillis(50))
          .exec(
              http("GET /api/v1/productores")
                  .get("/api/v1/productores?pagina=1&tamano=20")
                  .check(status().is(200)));

  {
    setUp(consulta.injectOpen(rampUsers(50).during(Duration.ofSeconds(20))))
        .protocols(httpProtocol)
        .assertions(
            global().responseTime().percentile3().lte(300),
            global().failedRequests().percent().lte(1.0));
  }

  /** JWT HS256 compatible con el emisor de tokens y con {@code TokenPrueba} del servicio. */
  static String jwt(String secreto, String rol) {
    long ahora = Instant.now().getEpochSecond();
    String encabezado =
        Base64.getUrlEncoder()
            .withoutPadding()
            .encodeToString("{\"alg\":\"HS256\",\"typ\":\"JWT\"}".getBytes(StandardCharsets.UTF_8));
    String carga =
        Base64.getUrlEncoder()
            .withoutPadding()
            .encodeToString(
                ("{\"iss\":\"ated-dev\",\"sub\":\"gatling\",\"rol\":\""
                        + rol
                        + "\",\"iat\":"
                        + ahora
                        + ",\"exp\":"
                        + (ahora + 3600)
                        + "}")
                    .getBytes(StandardCharsets.UTF_8));
    String contenido = encabezado + "." + carga;
    try {
      Mac mac = Mac.getInstance("HmacSHA256");
      mac.init(new SecretKeySpec(secreto.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
      String firma =
          Base64.getUrlEncoder()
              .withoutPadding()
              .encodeToString(mac.doFinal(contenido.getBytes(StandardCharsets.US_ASCII)));
      return contenido + "." + firma;
    } catch (Exception e) {
      throw new IllegalStateException("No se pudo firmar el JWT de carga", e);
    }
  }
}
