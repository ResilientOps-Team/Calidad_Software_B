package pe.ated.chasis.log;

import static org.assertj.core.api.Assertions.assertThat;

import ch.qos.logback.classic.Level;
import ch.qos.logback.classic.Logger;
import ch.qos.logback.classic.LoggerContext;
import ch.qos.logback.classic.spi.LoggingEvent;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import pe.ated.chasis.config.IdentidadServicio;

class JsonLayoutTest {

  private static final ObjectMapper MAPPER = new ObjectMapper();
  private static final List<String> CAMPOS =
      List.of("timestamp", "level", "service", "version", "node", "trace_id", "message");

  private final Logger logger = new LoggerContext().getLogger("prueba");
  private JsonLayout layout;

  @BeforeEach
  void preparar() {
    layout = new JsonLayout();
    layout.setIdentidad(new IdentidadServicio("padron-ciudadano", "0.1.0", "centro"));
    layout.start();
  }

  private JsonNode linea(Level nivel, String mensaje, Throwable excepcion, Map<String, String> mdc)
      throws Exception {
    LoggingEvent evento = new LoggingEvent("prueba", logger, nivel, mensaje, excepcion, null);
    evento.setMDCPropertyMap(mdc);
    String salida = layout.doLayout(evento);
    assertThat(salida).endsWith("}\n");
    assertThat(salida.strip()).doesNotContain("\n");
    return MAPPER.readTree(salida);
  }

  @Test
  void escribeLosSieteCamposDelEstandar() throws Exception {
    JsonNode json =
        linea(
            Level.INFO,
            "ciudadano consultado",
            null,
            Map.of("trace_id", "4bf92f3577b34da6a3ce929d0e0e4736"));

    assertThat(json.fieldNames()).toIterable().containsExactlyElementsOf(CAMPOS);
    assertThat(json.get("timestamp").asText())
        .matches("\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}\\.\\d{3}Z");
    assertThat(json.get("level").asText()).isEqualTo("INFO");
    assertThat(json.get("service").asText()).isEqualTo("padron-ciudadano");
    assertThat(json.get("version").asText()).isEqualTo("0.1.0");
    assertThat(json.get("node").asText()).isEqualTo("centro");
    assertThat(json.get("trace_id").asText()).isEqualTo("4bf92f3577b34da6a3ce929d0e0e4736");
    assertThat(json.get("message").asText()).isEqualTo("ciudadano consultado");
  }

  @Test
  void sinPeticionGeneraUnTraceIdNuevo() throws Exception {
    JsonNode json = linea(Level.INFO, "arranque", null, Map.of());

    assertThat(json.get("trace_id").asText()).matches("[0-9a-f]{32}");
  }

  @Test
  void unTraceIdEnBlancoTambienSeReemplaza() throws Exception {
    JsonNode json = linea(Level.INFO, "x", null, Map.of("trace_id", " "));

    assertThat(json.get("trace_id").asText()).matches("[0-9a-f]{32}");
  }

  @Test
  void convierteLosNivelesAlosDelEstandar() throws Exception {
    assertThat(linea(Level.TRACE, "m", null, Map.of()).get("level").asText()).isEqualTo("DEBUG");
    assertThat(linea(Level.DEBUG, "m", null, Map.of()).get("level").asText()).isEqualTo("DEBUG");
    assertThat(linea(Level.INFO, "m", null, Map.of()).get("level").asText()).isEqualTo("INFO");
    assertThat(linea(Level.WARN, "m", null, Map.of()).get("level").asText()).isEqualTo("WARN");
    assertThat(linea(Level.ERROR, "m", null, Map.of()).get("level").asText()).isEqualTo("ERROR");
  }

  @Test
  void escapaComillasSaltosDeLineaYCaracteresNoAscii() throws Exception {
    String mensaje = "dijo \"hola\"\n\tcon \\ y ñandú\r\u0001";

    JsonNode json = linea(Level.INFO, mensaje, null, Map.of());

    assertThat(json.get("message").asText()).isEqualTo(mensaje);
    StringBuilder crudo = new StringBuilder();
    JsonLayout.escapar(crudo, "ñ");
    assertThat(crudo).hasToString("\\u00f1");
  }

  @Test
  void deUnaExcepcionSoloEscribeSuTipo() throws Exception {
    JsonNode json =
        linea(Level.ERROR, "falló la consulta", new IllegalStateException("DNI 12345678"), Map.of());

    assertThat(json.get("message").asText()).isEqualTo("falló la consulta (IllegalStateException)");
    assertThat(json.toString()).doesNotContain("12345678");
  }

  @Test
  void sinIdentidadFijadaLaLeeDelEntorno() {
    JsonLayout sinIdentidad = new JsonLayout();
    sinIdentidad.start();

    LoggingEvent evento = new LoggingEvent("prueba", logger, Level.INFO, "m", null, null);
    evento.setMDCPropertyMap(Map.of());

    assertThat(sinIdentidad.isStarted()).isTrue();
    assertThat(sinIdentidad.doLayout(evento)).contains("\"service\":\"");
  }
}
