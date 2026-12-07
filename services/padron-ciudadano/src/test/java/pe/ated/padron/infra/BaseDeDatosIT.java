package pe.ated.padron.infra;

import org.junit.jupiter.api.BeforeEach;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.containers.CockroachContainer;

/**
 * Base de las pruebas de integración: el servicio completo contra un CockroachDB real, con la misma
 * versión que {@code deploy/docker-compose.yml}. Un solo contenedor para todas las clases: se
 * arranca la primera vez y Testcontainers lo apaga al terminar la JVM.
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
abstract class BaseDeDatosIT {

  static final CockroachContainer BASE = new CockroachContainer("cockroachdb/cockroach:v24.2.5");

  static {
    BASE.start();
  }

  @DynamicPropertySource
  static void conexion(DynamicPropertyRegistry registro) {
    registro.add("spring.datasource.url", BASE::getJdbcUrl);
    registro.add("spring.datasource.username", BASE::getUsername);
    registro.add("spring.datasource.password", BASE::getPassword);
  }

  @Autowired protected JdbcTemplate jdbc;

  /** Cada prueba parte de tablas vacías. */
  @BeforeEach
  void vaciarTablas() {
    jdbc.execute("DELETE FROM productores");
    jdbc.execute("DELETE FROM registros_fuente");
    jdbc.execute("DELETE FROM ciudadanos");
    jdbc.execute("DELETE FROM importaciones");
  }
}
