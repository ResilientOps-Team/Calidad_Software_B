package pe.ated.chasis.prueba;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import ch.qos.logback.classic.Logger;
import ch.qos.logback.classic.spi.ILoggingEvent;
import ch.qos.logback.core.read.ListAppender;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import pe.ated.chasis.seguridad.TokenPrueba;
import pe.ated.chasis.traza.PeticionFiltro;

@SpringBootTest(
    classes = AplicacionPrueba.class,
    properties = {
      "ated.service.name=servicio-prueba",
      "ated.service.version=1.2.3",
      "ated.nodo=norte",
      "ated.jwt.secret=" + TokenPrueba.SECRETO,
      "spring.mvc.problemdetails.enabled=true",
      "spring.web.resources.add-mappings=false",
      "spring.main.banner-mode=off"
    })
@AutoConfigureMockMvc
class ChasisIntegracionTest {

  private static final String TRAZA = "4bf92f3577b34da6a3ce929d0e0e4736";
  private static final String TRACEPARENT = "00-" + TRAZA + "-00f067aa0ba902b7-01";

  @Autowired private MockMvc mvc;

  private final ListAppender<ILoggingEvent> logs = new ListAppender<>();
  private Logger loggerDeAcceso;

  @BeforeEach
  void escucharLogs() {
    AplicacionPrueba.BASE_DE_DATOS_ARRIBA.set(true);
    loggerDeAcceso = (Logger) LoggerFactory.getLogger(PeticionFiltro.class);
    logs.start();
    loggerDeAcceso.addAppender(logs);
  }

  @AfterEach
  void dejarDeEscuchar() {
    loggerDeAcceso.detachAppender(logs);
  }

  private static String bearer(String rol) {
    return "Bearer " + TokenPrueba.valido("rosa", rol);
  }

  // --- salud ------------------------------------------------------------------------------------

  @Test
  void healthResponde200ConLosCuatroCamposSinToken() throws Exception {
    mvc.perform(get("/health"))
        .andExpect(status().isOk())
        .andExpect(jsonPath("$.status").value("UP"))
        .andExpect(jsonPath("$.service").value("servicio-prueba"))
        .andExpect(jsonPath("$.version").value("1.2.3"))
        .andExpect(jsonPath("$.node").value("norte"));
  }

  @Test
  void readyResponde200SiLasDependenciasResponden() throws Exception {
    mvc.perform(get("/ready"))
        .andExpect(status().isOk())
        .andExpect(jsonPath("$.status").value("UP"))
        .andExpect(jsonPath("$.dependencias.base-de-datos").value("UP"))
        .andExpect(jsonPath("$.dependencias.broker").value("UP"));
  }

  @Test
  void readyResponde503SiUnaDependenciaFallaOLanzaUnaExcepcion() throws Exception {
    AplicacionPrueba.BASE_DE_DATOS_ARRIBA.set(false);

    mvc.perform(get("/ready"))
        .andExpect(status().isServiceUnavailable())
        .andExpect(jsonPath("$.status").value("DOWN"))
        .andExpect(jsonPath("$.dependencias.base-de-datos").value("DOWN"))
        .andExpect(jsonPath("$.dependencias.broker").value("DOWN"));
  }

  // --- métricas ---------------------------------------------------------------------------------

  @Test
  void metricsExponeLasDosMetricasConSusEtiquetasYLaRutaConPlantilla() throws Exception {
    mvc.perform(get("/api/v1/items/id-con-datos-personales").header("Authorization", bearer("operador")))
        .andExpect(status().isOk());

    String texto =
        mvc.perform(get("/metrics"))
            .andExpect(status().isOk())
            .andExpect(content().contentTypeCompatibleWith(MediaType.TEXT_PLAIN))
            .andReturn()
            .getResponse()
            .getContentAsString();

    assertThat(texto)
        .contains("# TYPE http_requests_total counter")
        .contains("# TYPE http_request_duration_seconds histogram")
        .contains("service=\"servicio-prueba\"")
        .contains("route=\"/api/v1/items/{id}\"")
        .contains("status=\"200\"")
        .containsPattern("le=\"0\\.3\"")
        .containsPattern("le=\"2(\\.0)?\"")
        .doesNotContain("id-con-datos-personales");
  }

  @Test
  void laRutaInexistenteLlevaLaEtiquetaDesconocida() throws Exception {
    mvc.perform(get("/no/existe")).andExpect(status().isNotFound());

    String texto =
        mvc.perform(get("/metrics")).andReturn().getResponse().getContentAsString();

    assertThat(texto).contains("route=\"desconocida\"").contains("status=\"404\"");
  }

  // --- errores RFC 9457 y traceparent -----------------------------------------------------------

  @Test
  void unaRutaInexistenteResponde404ConProblemDetailsYReutilizaElTraceId() throws Exception {
    mvc.perform(get("/no/existe").header("traceparent", TRACEPARENT))
        .andExpect(status().isNotFound())
        .andExpect(content().contentTypeCompatibleWith("application/problem+json"))
        .andExpect(jsonPath("$.type").value("about:blank"))
        .andExpect(jsonPath("$.title").value("Not Found"))
        .andExpect(jsonPath("$.status").value(404))
        .andExpect(jsonPath("$.detail").isNotEmpty())
        .andExpect(jsonPath("$.trace_id").value(TRAZA));
  }

  @Test
  void sinTraceparentGeneraUnTraceIdNuevo() throws Exception {
    mvc.perform(get("/no/existe"))
        .andExpect(status().isNotFound())
        .andExpect(jsonPath("$.trace_id").value(org.hamcrest.Matchers.matchesPattern("[0-9a-f]{32}")))
        .andExpect(jsonPath("$.trace_id").value(org.hamcrest.Matchers.not("0".repeat(32))));
  }

  @Test
  void unTraceparentInvalidoSeIgnoraSinResponderConError() throws Exception {
    mvc.perform(get("/no/existe").header("traceparent", "esto-no-es-un-traceparent"))
        .andExpect(status().isNotFound())
        .andExpect(jsonPath("$.trace_id").value(org.hamcrest.Matchers.matchesPattern("[0-9a-f]{32}")));
  }

  @Test
  void unMetodoNoPermitidoResponde405EnProblemDetails() throws Exception {
    mvc.perform(post("/health").header("traceparent", TRACEPARENT))
        .andExpect(status().isMethodNotAllowed())
        .andExpect(content().contentTypeCompatibleWith("application/problem+json"))
        .andExpect(jsonPath("$.status").value(405))
        .andExpect(jsonPath("$.trace_id").value(TRAZA));
  }

  @Test
  void unParametroObligatorioQueFaltaResponde400EnProblemDetails() throws Exception {
    mvc.perform(get("/api/v1/requerido").header("Authorization", bearer("operador")))
        .andExpect(status().isBadRequest())
        .andExpect(content().contentTypeCompatibleWith("application/problem+json"))
        .andExpect(jsonPath("$.trace_id").isNotEmpty());
  }

  @Test
  void unaProblemaExceptionConErroresResponde422ConElDetalle() throws Exception {
    mvc.perform(get("/api/v1/invalido").header("Authorization", bearer("operador")).header("traceparent", TRACEPARENT))
        .andExpect(status().isUnprocessableEntity())
        .andExpect(content().contentTypeCompatibleWith("application/problem+json"))
        .andExpect(jsonPath("$.detail").value("1 error en la petición"))
        .andExpect(jsonPath("$.errors[0].pointer").value("#/dni"))
        .andExpect(jsonPath("$.errors[0].detail").value("debe tener 8 dígitos"))
        .andExpect(jsonPath("$.trace_id").value(TRAZA));
  }

  @Test
  void unErrorInesperadoResponde500SinFiltrarElTextoDeLaExcepcion() throws Exception {
    String cuerpo =
        mvc.perform(get("/api/v1/falla").header("Authorization", bearer("operador")))
            .andExpect(status().isInternalServerError())
            .andExpect(content().contentTypeCompatibleWith("application/problem+json"))
            .andExpect(jsonPath("$.detail").value("Error interno del servicio."))
            .andExpect(jsonPath("$.trace_id").isNotEmpty())
            .andReturn()
            .getResponse()
            .getContentAsString();

    assertThat(cuerpo).doesNotContain("12345678").doesNotContain("secreto");
    assertThat(logs.list)
        .anySatisfy(
            e ->
                assertThat(e.getFormattedMessage())
                    .startsWith("GET /api/v1/falla 500 ")
                    .doesNotContain("12345678"));
  }

  // --- seguridad --------------------------------------------------------------------------------

  @Test
  void sinTokenLaApiResponde401EnProblemDetailsConTraceId() throws Exception {
    mvc.perform(get("/api/v1/items/1").header("traceparent", TRACEPARENT))
        .andExpect(status().isUnauthorized())
        .andExpect(header().string("WWW-Authenticate", "Bearer"))
        .andExpect(content().contentTypeCompatibleWith("application/problem+json"))
        .andExpect(jsonPath("$.status").value(401))
        .andExpect(jsonPath("$.title").value("Unauthorized"))
        .andExpect(jsonPath("$.trace_id").value(TRAZA));
  }

  @Test
  void unTokenConFirmaInvalidaResponde401() throws Exception {
    String falso =
        TokenPrueba.firmar(
            "otro-secreto",
            java.util.Map.of("alg", "HS256"),
            TokenPrueba.carga("rosa", "operador", 100));

    mvc.perform(get("/api/v1/items/1").header("Authorization", "Bearer " + falso))
        .andExpect(status().isUnauthorized())
        .andExpect(jsonPath("$.detail").value(org.hamcrest.Matchers.containsString("Firma inválida")));
  }

  @Test
  void unEsquemaDistintoDeBearerResponde401() throws Exception {
    mvc.perform(get("/api/v1/items/1").header("Authorization", "Basic abc"))
        .andExpect(status().isUnauthorized());
  }

  @Test
  void conTokenValidoLaApiResponde200() throws Exception {
    mvc.perform(get("/api/v1/items/abc").header("Authorization", bearer("funcionario")))
        .andExpect(status().isOk())
        .andExpect(jsonPath("$.id").value("abc"))
        .andExpect(jsonPath("$.usuario").value("rosa"))
        .andExpect(jsonPath("$.rol").value("funcionario"));
  }

  @Test
  void unRolInsuficienteResponde403() throws Exception {
    mvc.perform(get("/api/v1/solo-operador").header("Authorization", bearer("funcionario")))
        .andExpect(status().isForbidden())
        .andExpect(content().contentTypeCompatibleWith("application/problem+json"))
        .andExpect(jsonPath("$.detail").value("Esta operación exige el rol operador."));
  }

  @Test
  void elRolCorrectoPasa() throws Exception {
    mvc.perform(get("/api/v1/solo-operador").header("Authorization", bearer("operador")))
        .andExpect(status().isOk())
        .andExpect(jsonPath("$.usuario").value("rosa"));
  }

  @Test
  void healthReadyYMetricsNoExigenToken() throws Exception {
    mvc.perform(get("/health")).andExpect(status().isOk());
    mvc.perform(get("/ready")).andExpect(status().isOk());
    mvc.perform(get("/metrics")).andExpect(status().isOk());
  }

  // --- logs -------------------------------------------------------------------------------------

  @Test
  void cadaPeticionDejaUnaLineaDeLogConSuTraceIdYSinDatosPersonales() throws Exception {
    mvc.perform(
            get("/api/v1/items/12345678")
                .header("Authorization", bearer("operador"))
                .header("traceparent", TRACEPARENT))
        .andExpect(status().isOk());

    assertThat(logs.list)
        .anySatisfy(
            evento -> {
              assertThat(evento.getFormattedMessage()).startsWith("GET /api/v1/items/{id} 200 ");
              assertThat(evento.getFormattedMessage()).doesNotContain("12345678");
              assertThat(evento.getMDCPropertyMap()).containsEntry("trace_id", TRAZA);
            });
  }
}
