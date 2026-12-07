package pe.ated.padron;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.ApplicationContext;

@SpringBootTest
class PadronApplicationTest {

  @Autowired private ApplicationContext contexto;

  @Test
  void elContextoDeSpringArranca() {
    assertThat(contexto.getId()).isNotBlank();
    assertThat(contexto.getEnvironment().getProperty("spring.application.name"))
        .isEqualTo("padron-ciudadano");
  }
}
