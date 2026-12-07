package pe.ated.padron.infra;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Un {@code motor-coincidencias} de mentira para las pruebas de integración: responde con el
 * formato del contrato, y considera iguales (score 0,97) a los registros cuyo nombre completo es el
 * mismo sin distinguir mayúsculas ni tildes. Se le puede hacer fallar con {@link #fallarCon(int)}.
 */
public final class MotorFalso {

  private static final ObjectMapper JSON = new ObjectMapper();

  private final HttpServer servidor;
  private final AtomicInteger llamadas = new AtomicInteger();
  private volatile int estado = 200;

  public MotorFalso() {
    try {
      servidor = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
    } catch (IOException e) {
      throw new IllegalStateException(e);
    }
    servidor.createContext(
        "/api/v1/agrupar",
        intercambio -> {
          llamadas.incrementAndGet();
          byte[] peticion = intercambio.getRequestBody().readAllBytes();
          int actual = estado;
          byte[] cuerpo =
              (actual == 200 ? responder(JSON.readTree(peticion)) : "{}")
                  .getBytes(StandardCharsets.UTF_8);
          intercambio.getResponseHeaders().add("Content-Type", "application/json");
          intercambio.sendResponseHeaders(actual, cuerpo.length);
          intercambio.getResponseBody().write(cuerpo);
          intercambio.close();
        });
    servidor.start();
  }

  public String url() {
    return "http://127.0.0.1:" + servidor.getAddress().getPort();
  }

  /** Desde ahora responde con este código HTTP (por ejemplo 503). */
  public void fallarCon(int codigo) {
    estado = codigo;
  }

  /** Vuelve a responder con normalidad. */
  public void recuperar() {
    estado = 200;
  }

  public int llamadas() {
    return llamadas.get();
  }

  private static String responder(JsonNode peticion) {
    List<String> ids = new ArrayList<>();
    List<String> nombres = new ArrayList<>();
    for (JsonNode registro : peticion.path("registros")) {
      ids.add(registro.path("id").asText());
      nombres.add(
          clave(
              registro.path("nombres").asText(),
              registro.path("apellido_paterno").asText(),
              registro.path("apellido_materno").asText("")));
    }
    ArrayNode pares = JSON.createArrayNode();
    for (int i = 0; i < ids.size(); i++) {
      for (int j = i + 1; j < ids.size(); j++) {
        if (nombres.get(i).equals(nombres.get(j))) {
          ObjectNode par = pares.addObject();
          par.put("a", ids.get(i));
          par.put("b", ids.get(j));
          par.put("score", 0.97);
        }
      }
    }
    ObjectNode respuesta = JSON.createObjectNode();
    respuesta.putArray("grupos");
    respuesta.set("pares", pares);
    respuesta.put("algoritmo", "falso-1");
    return respuesta.toString();
  }

  private static String clave(String... partes) {
    String texto = String.join(" ", partes).toLowerCase(Locale.ROOT).strip();
    return Normalizer.normalize(texto, Normalizer.Form.NFD).replaceAll("\\p{M}+", "");
  }
}
