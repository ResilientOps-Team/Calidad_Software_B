package pe.ated.padron.infra;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;

/** El servicio arranca completo: migraciones, chasis y conexión a la base. */
class PadronApplicationIT extends BaseDeDatosIT {

  @Autowired private TestRestTemplate http;

  @Test
  void flywayCreaElEsquema() {
    Long tablas =
        jdbc.queryForObject(
            "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public' "
                + "AND table_name IN ('importaciones', 'ciudadanos', 'registros_fuente', 'productores')",
            Long.class);

    assertThat(tablas).isEqualTo(4);
  }

  @Test
  void healthResponde() {
    ResponseEntity<Map> respuesta = http.getForEntity("/health", Map.class);

    assertThat(respuesta.getStatusCode()).isEqualTo(HttpStatus.OK);
    assertThat(respuesta.getBody()).containsEntry("status", "UP");
  }

  @Test
  void readyCompruebaLaBaseDeDatos() {
    ResponseEntity<Map> respuesta = http.getForEntity("/ready", Map.class);

    assertThat(respuesta.getStatusCode()).isEqualTo(HttpStatus.OK);
    @SuppressWarnings("unchecked")
    Map<String, String> dependencias = (Map<String, String>) respuesta.getBody().get("dependencias");
    assertThat(dependencias).containsEntry("base-de-datos", "UP");
  }

  @Test
  void metricsExponeLasPeticionesEnFormatoPrometheus() {
    http.getForEntity("/health", Map.class); // las métricas HTTP aparecen con la primera petición

    ResponseEntity<String> respuesta = http.getForEntity("/metrics", String.class);

    assertThat(respuesta.getStatusCode()).isEqualTo(HttpStatus.OK);
    assertThat(respuesta.getBody())
        .contains("# TYPE http_requests_total counter")
        .contains("service=\"padron-ciudadano\"");
  }
}
