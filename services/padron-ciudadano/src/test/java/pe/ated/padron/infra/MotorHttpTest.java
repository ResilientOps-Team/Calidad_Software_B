package pe.ated.padron.infra;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import io.github.resilience4j.circuitbreaker.CircuitBreakerConfig;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import pe.ated.padron.domain.MotorCoincidencias.ParSimilar;
import pe.ated.padron.domain.MotorCoincidencias.RegistroComparable;
import pe.ated.padron.domain.MotorNoDisponibleException;

/** El cliente del motor contra un servidor HTTP falso: respuestas, reintentos y circuito. */
class MotorHttpTest {

  private static final String RESPUESTA_OK =
      """
      {"grupos":[["a","b"]],"pares":[{"a":"n0","b":"n1","score":0.9644}],"algoritmo":"jw-ponderado-1"}
      """;

  private HttpServer servidor;
  private final AtomicInteger llamadas = new AtomicInteger();
  private final List<String> cuerpos = Collections.synchronizedList(new ArrayList<>());
  private volatile int[] estados = {200};
  private volatile long demoraMs = 0;

  @BeforeEach
  void arrancarMotorFalso() throws IOException {
    servidor = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
    servidor.createContext(
        "/api/v1/agrupar",
        intercambio -> {
          int n = llamadas.getAndIncrement();
          cuerpos.add(new String(intercambio.getRequestBody().readAllBytes(), StandardCharsets.UTF_8));
          if (demoraMs > 0) {
            try {
              Thread.sleep(demoraMs);
            } catch (InterruptedException e) {
              Thread.currentThread().interrupt();
            }
          }
          int estado = estados[Math.min(n, estados.length - 1)];
          responder(intercambio, estado, estado == 200 ? RESPUESTA_OK : "{}");
        });
    servidor.start();
  }

  @AfterEach
  void apagarMotorFalso() {
    servidor.stop(0);
  }

  private static void responder(HttpExchange intercambio, int estado, String cuerpo)
      throws IOException {
    byte[] bytes = cuerpo.getBytes(StandardCharsets.UTF_8);
    intercambio.getResponseHeaders().add("Content-Type", "application/json");
    intercambio.sendResponseHeaders(estado, bytes.length);
    intercambio.getResponseBody().write(bytes);
    intercambio.close();
  }

  private MotorHttp cliente() {
    return cliente(Duration.ofSeconds(2), MotorHttp.configuracionDelCircuito());
  }

  private MotorHttp cliente(Duration timeout, CircuitBreakerConfig circuito) {
    return new MotorHttp(
        "http://127.0.0.1:" + servidor.getAddress().getPort(),
        timeout,
        Duration.ofMillis(10),
        circuito);
  }

  private static List<RegistroComparable> lote() {
    return List.of(
        new RegistroComparable("n0", "ANA", "TORRES", "RAMOS", LocalDate.of(1985, 3, 14)),
        new RegistroComparable("n1", "ANA", "TORRES", null, null));
  }

  @Test
  void enviaElLoteConElFormatoDelContratoYDevuelveLosPares() {
    List<ParSimilar> pares = cliente().agrupar(lote(), 0.92);

    assertThat(pares).containsExactly(new ParSimilar("n0", "n1", 0.9644));
    assertThat(cuerpos).hasSize(1);
    assertThat(cuerpos.get(0))
        .contains("\"umbral\":0.92")
        .contains(
            "{\"id\":\"n0\",\"nombres\":\"ANA\",\"apellido_paterno\":\"TORRES\","
                + "\"apellido_materno\":\"RAMOS\",\"fecha_nacimiento\":\"1985-03-14\"}")
        // Lo que no se sabe no se envía.
        .contains("{\"id\":\"n1\",\"nombres\":\"ANA\",\"apellido_paterno\":\"TORRES\"}");
  }

  @Test
  void reintentaUnaVezSiElMotorDaUn503() {
    estados = new int[] {503, 200};

    List<ParSimilar> pares = cliente().agrupar(lote(), 0.92);

    assertThat(pares).hasSize(1);
    assertThat(llamadas).hasValue(2);
  }

  @Test
  void despuesDelReintentoSeRindeYAvisaQueNoEstaDisponible() {
    estados = new int[] {502, 504, 503};

    assertThatThrownBy(() -> cliente().agrupar(lote(), 0.92))
        .isInstanceOf(MotorNoDisponibleException.class)
        .hasMessageContaining("504");

    assertThat(llamadas).hasValue(2);
  }

  @Test
  void unErrorDelMotorNoSeReintentaPeroTampocoSeEsconde() {
    estados = new int[] {500};

    assertThatThrownBy(() -> cliente().agrupar(lote(), 0.92))
        .isInstanceOf(MotorNoDisponibleException.class)
        .hasMessageContaining("500");

    assertThat(llamadas).hasValue(1);
  }

  @Test
  void unaPeticionRechazadaPorElMotorNoSeReintenta() {
    estados = new int[] {422};

    assertThatThrownBy(() -> cliente().agrupar(lote(), 0.92))
        .isInstanceOf(MotorNoDisponibleException.class)
        .hasMessageContaining("422");

    assertThat(llamadas).hasValue(1);
  }

  @Test
  void siElMotorNoContestaATiempoSeRinde() {
    demoraMs = 600;

    assertThatThrownBy(
            () ->
                cliente(Duration.ofMillis(150), MotorHttp.configuracionDelCircuito())
                    .agrupar(lote(), 0.92))
        .isInstanceOf(MotorNoDisponibleException.class);
  }

  @Test
  void siNadieEscuchaEnLaDireccionDelMotorSeRinde() throws IOException {
    int puertoCerrado;
    try (var libre = new java.net.ServerSocket(0)) {
      puertoCerrado = libre.getLocalPort();
    }
    MotorHttp sinMotor =
        new MotorHttp(
            "http://127.0.0.1:" + puertoCerrado,
            Duration.ofMillis(500),
            Duration.ofMillis(10),
            MotorHttp.configuracionDelCircuito());

    assertThatThrownBy(() -> sinMotor.agrupar(lote(), 0.92))
        .isInstanceOf(MotorNoDisponibleException.class)
        .hasMessageContaining("conectar");
  }

  @Test
  void unaRespuestaQueNoSeEntiendeEsUnMotorNoDisponible() {
    servidor.removeContext("/api/v1/agrupar");
    servidor.createContext(
        "/api/v1/agrupar", intercambio -> responder(intercambio, 200, "esto no es json"));

    assertThatThrownBy(() -> cliente().agrupar(lote(), 0.92))
        .isInstanceOf(MotorNoDisponibleException.class);
  }

  @Test
  void unaRespuestaSinParesEsUnMotorNoDisponible() {
    servidor.removeContext("/api/v1/agrupar");
    servidor.createContext("/api/v1/agrupar", intercambio -> responder(intercambio, 200, "{}"));

    assertThatThrownBy(() -> cliente().agrupar(lote(), 0.92))
        .isInstanceOf(MotorNoDisponibleException.class)
        .hasMessageContaining("sin pares");
  }

  @Test
  void elCircuitoSeAbreCuandoElMotorFallaYYaNoSeLlama() {
    estados = new int[] {503};
    CircuitBreakerConfig circuito = MotorHttp.configuracionDelCircuito(4, 2, Duration.ofMinutes(1));
    MotorHttp motor = cliente(Duration.ofSeconds(2), circuito);

    assertThatThrownBy(() -> motor.agrupar(lote(), 0.92))
        .isInstanceOf(MotorNoDisponibleException.class);
    assertThatThrownBy(() -> motor.agrupar(lote(), 0.92))
        .isInstanceOf(MotorNoDisponibleException.class);
    int llamadasAntes = llamadas.get();

    assertThatThrownBy(() -> motor.agrupar(lote(), 0.92))
        .isInstanceOf(MotorNoDisponibleException.class)
        .hasMessageContaining("circuito abierto");

    assertThat(llamadas).hasValue(llamadasAntes);
  }
}
