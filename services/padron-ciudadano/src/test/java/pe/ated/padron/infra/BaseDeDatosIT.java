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
 * versión que {@code deploy/docker-compose.yml}, y un motor de coincidencias de mentira. Un solo
 * contenedor para todas las clases: se arranca la primera vez y Testcontainers lo apaga al
 * terminar la JVM.
 */
@SpringBootTest(
    webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
    properties = {
      "ated.jwt.secret=" + BaseDeDatosIT.SECRETO_JWT,
      // Que el reintento programado no consolide importaciones pendientes en mitad de una prueba.
      "ated.reintento.inicial=1h"
    })
public abstract class BaseDeDatosIT {

  /** Secreto solo para pruebas. */
  public static final String SECRETO_JWT = "secreto-solo-para-pruebas";

  protected static final CockroachContainer BASE =
      new CockroachContainer("cockroachdb/cockroach:v24.2.5");

  protected static final MotorFalso MOTOR = new MotorFalso();

  static {
    BASE.start();
  }

  @DynamicPropertySource
  static void conexion(DynamicPropertyRegistry registro) {
    // Como en application.properties: sin este parámetro el driver no agrupa los INSERT por lotes.
    registro.add(
        "spring.datasource.url",
        () -> BASE.getJdbcUrl() + (BASE.getJdbcUrl().contains("?") ? "&" : "?")
            + "reWriteBatchedInserts=true");
    registro.add("spring.datasource.username", BASE::getUsername);
    registro.add("spring.datasource.password", BASE::getPassword);
    registro.add("ated.motor.url", MOTOR::url);
  }

  @Autowired protected JdbcTemplate jdbc;

  /** Cada prueba parte de tablas vacías y con el motor funcionando. */
  @BeforeEach
  protected void prepararLaBase() {
    MOTOR.recuperar();
    jdbc.execute("DELETE FROM productores");
    jdbc.execute("DELETE FROM registros_fuente");
    jdbc.execute("DELETE FROM ciudadanos");
    jdbc.execute("DELETE FROM importaciones");
  }
}
