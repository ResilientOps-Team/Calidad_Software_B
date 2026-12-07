package pe.ated.padron.api;

import static org.assertj.core.api.Assertions.assertThat;

import com.fasterxml.jackson.databind.JsonNode;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.LocalDate;
import java.util.Random;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import pe.ated.padron.infra.BaseDeDatosIT;

/** Un CSV de 10 000 registros se importa completo, sin errores, en un tiempo razonable. */
class ImportacionGrandeIT extends BaseDeDatosIT {

  private static final int REGISTROS = 10_000;

  private static final String[] NOMBRES = {
    "Ana", "Luis", "María", "José", "Rosa", "Carlos", "Elena", "Pedro", "Lucía", "Jorge"
  };
  private static final String[] APELLIDOS = {
    "Quispe", "Flores", "Huamán", "Rojas", "Mamani", "Condori", "Torres", "Vargas", "Castillo", "Soto",
    "Ramos", "Chávez", "Mendoza", "Gutiérrez", "Paredes", "Ccahuana", "Apaza", "Villanueva"
  };

  @Autowired private TestRestTemplate http;

  private static String csv() {
    Random azar = new Random(42);
    LocalDate base = LocalDate.of(1940, 1, 1);
    StringBuilder csv =
        new StringBuilder(
            "id_registro,dni,nombres,apellido_paterno,apellido_materno,fecha_nacimiento,sexo,"
                + "ubigeo_domicilio\n");
    for (int i = 0; i < REGISTROS; i++) {
      // Uno de cada siete llega sin DNI, como en las fuentes reales.
      String dni = i % 7 == 0 ? "" : "%08d".formatted(10_000_000 + i * 7);
      csv.append("MINSA-%07d,%s,%s,%s,%s,%s,F,150101%n".formatted(
          i,
          dni,
          NOMBRES[azar.nextInt(NOMBRES.length)] + " " + NOMBRES[azar.nextInt(NOMBRES.length)],
          APELLIDOS[azar.nextInt(APELLIDOS.length)],
          APELLIDOS[azar.nextInt(APELLIDOS.length)],
          base.plusDays(azar.nextInt(25_000))));
    }
    return csv.toString();
  }

  @Test
  void diezMilRegistrosSeImportanSinErrores() {
    HttpHeaders cabeceras = new HttpHeaders();
    cabeceras.setBearerAuth(TokenPrueba.de(SECRETO_JWT, "operador"));
    cabeceras.setContentType(MediaType.MULTIPART_FORM_DATA);
    MultiValueMap<String, Object> cuerpo = new LinkedMultiValueMap<>();
    cuerpo.add(
        "archivo",
        new ByteArrayResource(csv().getBytes(StandardCharsets.UTF_8)) {
          @Override
          public String getFilename() {
            return "minsa_10000.csv";
          }
        });

    long inicio = System.nanoTime();
    ResponseEntity<JsonNode> respuesta =
        http.exchange(
            "/api/v1/importaciones",
            HttpMethod.POST,
            new HttpEntity<>(cuerpo, cabeceras),
            JsonNode.class);
    Duration duracion = Duration.ofNanos(System.nanoTime() - inicio);

    assertThat(respuesta.getStatusCode()).isEqualTo(HttpStatus.CREATED);
    JsonNode importacion = respuesta.getBody();
    assertThat(importacion.path("estado").asText()).isEqualTo("completada");
    assertThat(importacion.path("registros_leidos").asInt()).isEqualTo(REGISTROS);
    assertThat(importacion.path("registros_invalidos").asInt()).isZero();
    assertThat(importacion.path("errores")).isEmpty();
    assertThat(
            importacion.path("ciudadanos_nuevos").asInt()
                + importacion.path("duplicados_fusionados").asInt())
        .isEqualTo(REGISTROS);
    assertThat(jdbc.queryForObject("SELECT count(*) FROM registros_fuente", Long.class))
        .isEqualTo(REGISTROS);
    assertThat(
            jdbc.queryForObject(
                "SELECT count(*) FROM registros_fuente WHERE ciudadano_id IS NULL", Long.class))
        .isZero();
    System.out.printf("Importación de %d registros: %d ms%n", REGISTROS, duracion.toMillis());
    assertThat(duracion).isLessThan(Duration.ofSeconds(60));
  }
}
