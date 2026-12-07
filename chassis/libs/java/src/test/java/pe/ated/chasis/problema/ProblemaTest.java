package pe.ated.chasis.problema;

import static org.assertj.core.api.Assertions.assertThat;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockHttpServletResponse;

class ProblemaTest {

  @Test
  void escribeLosCincoCamposConElTipoDeContenidoDelEstandar() throws Exception {
    MockHttpServletResponse respuesta = new MockHttpServletResponse();

    ProblemaHttp.escribir(
        respuesta, new ObjectMapper(), 401, "Falta el token.", "4bf92f3577b34da6a3ce929d0e0e4736");

    JsonNode json = new ObjectMapper().readTree(respuesta.getContentAsString());
    assertThat(respuesta.getStatus()).isEqualTo(401);
    assertThat(respuesta.getContentType()).startsWith("application/problem+json");
    assertThat(json.get("type").asText()).isEqualTo("about:blank");
    assertThat(json.get("title").asText()).isEqualTo("Unauthorized");
    assertThat(json.get("status").asInt()).isEqualTo(401);
    assertThat(json.get("detail").asText()).isEqualTo("Falta el token.");
    assertThat(json.get("trace_id").asText()).isEqualTo("4bf92f3577b34da6a3ce929d0e0e4736");
  }

  @Test
  void unCodigoDesconocidoTieneUnTituloGenerico() {
    assertThat(ProblemaHttp.titulo(299)).isEqualTo("Error");
    assertThat(ProblemaHttp.titulo(404)).isEqualTo("Not Found");
  }

  @Test
  void laExcepcionGuardaSuEstadoYUnaCopiaDeLosErrores() {
    List<ProblemaException.Detalle> detalles =
        List.of(new ProblemaException.Detalle("#/a", "mal"));

    ProblemaException sin = new ProblemaException(404, "no existe");
    ProblemaException con = new ProblemaException(422, "inválido", detalles);

    assertThat(sin.estado()).isEqualTo(404);
    assertThat(sin.getMessage()).isEqualTo("no existe");
    assertThat(sin.errores()).isEmpty();
    assertThat(con.errores()).containsExactlyElementsOf(detalles);
  }
}
