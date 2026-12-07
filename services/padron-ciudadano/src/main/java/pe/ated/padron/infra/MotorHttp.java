package pe.ated.padron.infra;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import io.github.resilience4j.circuitbreaker.CallNotPermittedException;
import io.github.resilience4j.circuitbreaker.CircuitBreaker;
import io.github.resilience4j.circuitbreaker.CircuitBreakerConfig;
import io.github.resilience4j.core.IntervalFunction;
import io.github.resilience4j.retry.Retry;
import io.github.resilience4j.retry.RetryConfig;
import java.net.http.HttpClient;
import java.time.Duration;
import java.util.List;
import java.util.function.Supplier;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.MediaType;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import pe.ated.padron.domain.MotorCoincidencias;
import pe.ated.padron.domain.MotorNoDisponibleException;

/**
 * Cliente HTTP de {@code motor-coincidencias} ({@code POST /api/v1/agrupar}).
 *
 * <p>Sigue lo que el contrato del motor pide a sus consumidores:
 *
 * <ul>
 *   <li><b>Timeout</b> de conexión y de lectura (2 s por defecto, el de los servicios del chasis).
 *   <li><b>Un solo reintento</b>, con espera, y solo si el fallo es de conexión o un 502, 503 o 504.
 *       Un 4xx significa que la petición es incorrecta y un 500 que el motor falló al procesarla:
 *       repetirlos no arregla nada, y un lote grande reintentado duplica el trabajo del servidor.
 *   <li><b>Cortacircuitos</b>: si la mitad de las últimas llamadas fallan, deja de llamar al motor
 *       unos segundos en lugar de hacer esperar a cada importación.
 * </ul>
 *
 * Cualquier fallo se informa como {@link MotorNoDisponibleException}: el padrón no pierde datos,
 * deja la importación pendiente.
 */
public final class MotorHttp implements MotorCoincidencias {

  private static final Logger LOG = LoggerFactory.getLogger(MotorHttp.class);

  /** El motor se llamó pero no pudo atender: transitorio si vale la pena repetir la llamada. */
  private static final class FalloDelMotor extends RuntimeException {
    private static final long serialVersionUID = 1L;
    private final transient boolean reintentable;

    FalloDelMotor(String mensaje, boolean reintentable, Throwable causa) {
      super(mensaje, causa);
      this.reintentable = reintentable;
    }
  }

  @JsonInclude(JsonInclude.Include.NON_NULL)
  record RegistroPeticion(
      String id,
      String nombres,
      @JsonProperty("apellido_paterno") String apellidoPaterno,
      @JsonProperty("apellido_materno") String apellidoMaterno,
      @JsonProperty("fecha_nacimiento") String fechaNacimiento) {}

  record Peticion(List<RegistroPeticion> registros, double umbral) {}

  @JsonIgnoreProperties(ignoreUnknown = true)
  record Par(String a, String b, double score) {}

  @JsonIgnoreProperties(ignoreUnknown = true)
  record Respuesta(List<Par> pares) {}

  private final RestClient cliente;
  private final Retry reintento;
  private final CircuitBreaker cortacircuitos;

  /** Con los valores por defecto: un reintento a los 200 ms y circuito abierto 10 s. */
  public MotorHttp(String urlBase, Duration timeout) {
    this(urlBase, timeout, Duration.ofMillis(200), configuracionDelCircuito());
  }

  MotorHttp(
      String urlBase, Duration timeout, Duration esperaReintento, CircuitBreakerConfig circuito) {
    HttpClient http = HttpClient.newBuilder().connectTimeout(timeout).build();
    JdkClientHttpRequestFactory fabrica = new JdkClientHttpRequestFactory(http);
    fabrica.setReadTimeout(timeout);
    this.cliente = RestClient.builder().baseUrl(urlBase).requestFactory(fabrica).build();
    this.reintento =
        Retry.of(
            "motor-coincidencias",
            RetryConfig.custom()
                .maxAttempts(2)
                .intervalFunction(IntervalFunction.ofExponentialBackoff(esperaReintento, 2.0))
                .retryOnException(e -> e instanceof FalloDelMotor f && f.reintentable)
                .build());
    this.cortacircuitos = CircuitBreaker.of("motor-coincidencias", circuito);
  }

  static CircuitBreakerConfig configuracionDelCircuito() {
    return configuracionDelCircuito(10, 5, Duration.ofSeconds(10));
  }

  static CircuitBreakerConfig configuracionDelCircuito(
      int ventana, int minimoDeLlamadas, Duration abierto) {
    return CircuitBreakerConfig.custom()
        .slidingWindowSize(ventana)
        .minimumNumberOfCalls(minimoDeLlamadas)
        .failureRateThreshold(50)
        .waitDurationInOpenState(abierto)
        .recordException(e -> e instanceof FalloDelMotor)
        .build();
  }

  @Override
  public List<ParSimilar> agrupar(List<RegistroComparable> registros, double umbral) {
    Peticion peticion =
        new Peticion(registros.stream().map(MotorHttp::aPeticion).toList(), umbral);
    Supplier<List<ParSimilar>> llamada = () -> enviar(peticion);
    Supplier<List<ParSimilar>> conReintento = Retry.decorateSupplier(reintento, llamada);
    Supplier<List<ParSimilar>> protegida =
        CircuitBreaker.decorateSupplier(cortacircuitos, conReintento);
    try {
      return protegida.get();
    } catch (CallNotPermittedException e) {
      throw new MotorNoDisponibleException(
          "el motor de coincidencias no responde (circuito abierto)", e);
    } catch (FalloDelMotor e) {
      throw new MotorNoDisponibleException(e.getMessage(), e);
    }
  }

  private List<ParSimilar> enviar(Peticion peticion) {
    try {
      Respuesta respuesta =
          cliente
              .post()
              .uri("/api/v1/agrupar")
              .contentType(MediaType.APPLICATION_JSON)
              .body(peticion)
              .retrieve()
              .onStatus(
                  HttpStatusCode::isError,
                  (req, res) -> {
                    throw fallo(res.getStatusCode().value());
                  })
              .body(Respuesta.class);
      if (respuesta == null || respuesta.pares() == null) {
        throw new MotorNoDisponibleException("el motor respondió sin pares");
      }
      return respuesta.pares().stream()
          .map(p -> new ParSimilar(p.a(), p.b(), p.score()))
          .toList();
    } catch (ResourceAccessException e) {
      throw new FalloDelMotor("no se pudo conectar con el motor de coincidencias", true, e);
    } catch (RestClientException e) {
      throw new MotorNoDisponibleException("el motor respondió algo que no se entiende", e);
    }
  }

  private static RuntimeException fallo(int estado) {
    if (estado == 502 || estado == 503 || estado == 504) {
      return new FalloDelMotor("el motor respondió " + estado, true, null);
    }
    if (estado >= 500) {
      return new FalloDelMotor("el motor respondió " + estado, false, null);
    }
    // Un 4xx es una petición que el motor rechaza: es un error nuestro, no del motor.
    LOG.error("el motor rechazó la petición con {}", estado);
    return new MotorNoDisponibleException("el motor rechazó la petición (" + estado + ")");
  }

  private static RegistroPeticion aPeticion(RegistroComparable r) {
    return new RegistroPeticion(
        r.id(),
        r.nombres(),
        r.apellidoPaterno(),
        r.apellidoMaterno(),
        r.fechaNacimiento() == null ? null : r.fechaNacimiento().toString());
  }
}
