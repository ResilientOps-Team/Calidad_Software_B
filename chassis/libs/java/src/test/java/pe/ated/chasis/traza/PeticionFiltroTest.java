package pe.ated.chasis.traza;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import jakarta.servlet.ServletException;
import org.junit.jupiter.api.Test;
import org.slf4j.MDC;
import org.springframework.mock.web.MockFilterChain;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import pe.ated.chasis.metricas.MetricasHttp;

class PeticionFiltroTest {

  private final SimpleMeterRegistry registro = new SimpleMeterRegistry();
  private final PeticionFiltro filtro = new PeticionFiltro(new MetricasHttp(registro));

  @Test
  void siLaCadenaLanzaUnaExcepcionSeRegistraComo500YSeLimpiaElMdc() {
    MockHttpServletRequest peticion = new MockHttpServletRequest("GET", "/algo");
    MockFilterChain cadena =
        new MockFilterChain() {
          @Override
          public void doFilter(jakarta.servlet.ServletRequest rq, jakarta.servlet.ServletResponse rs)
              throws ServletException {
            assertThat(MDC.get(Traza.CLAVE_MDC)).matches("[0-9a-f]{32}");
            throw new ServletException("falló");
          }
        };

    assertThatThrownBy(() -> filtro.doFilter(peticion, new MockHttpServletResponse(), cadena))
        .isInstanceOf(ServletException.class);

    assertThat(registro.get("http.requests").tag("status", "500").tag("route", "desconocida").counter().count())
        .isEqualTo(1.0);
    assertThat(MDC.get(Traza.CLAVE_MDC)).isNull();
  }

  @Test
  void dejaLaTrazaVigenteEnLaPeticion() throws Exception {
    MockHttpServletRequest peticion = new MockHttpServletRequest("GET", "/algo");
    peticion.addHeader(Traza.CABECERA, "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01");

    filtro.doFilter(peticion, new MockHttpServletResponse(), new MockFilterChain());

    assertThat(peticion.getAttribute(Traza.ATRIBUTO))
        .isInstanceOfSatisfying(
            Traza.class, t -> assertThat(t.traceId()).isEqualTo("4bf92f3577b34da6a3ce929d0e0e4736"));
  }
}
