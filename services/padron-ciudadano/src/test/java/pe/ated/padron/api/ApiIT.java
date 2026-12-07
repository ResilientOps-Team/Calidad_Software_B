package pe.ated.padron.api;

import static org.assertj.core.api.Assertions.assertThat;

import com.fasterxml.jackson.databind.JsonNode;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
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
import pe.ated.padron.application.ReintentarPendientes;
import pe.ated.padron.infra.BaseDeDatosIT;

/** La API completa, de punta a punta: HTTP, JWT, casos de uso, CockroachDB y el motor (falso). */
class ApiIT extends BaseDeDatosIT {

  private static final String CABECERA_MINSA =
      "id_registro,dni,nombres,apellido_paterno,apellido_materno,fecha_nacimiento,sexo,"
          + "ubigeo_domicilio\n";
  private static final String CABECERA_MINAGRI =
      "CODIGO;NRO_DOCUMENTO;APELLIDOS;NOMBRES;FEC_NACIMIENTO;DEPARTAMENTO;PROVINCIA;DISTRITO;"
          + "CULTIVO;HECTAREAS;CELULAR;CORREO\n";

  /** Ana aparece dos veces (una sin DNI), Luis una, y hay una fila inválida. */
  private static final String MINSA_CON_DUPLICADO =
      CABECERA_MINSA
          + "MINSA-1,42388604,Ana,Torres,Ramos,1985-03-14,F,150101\n"
          + "MINSA-2,10000001,Luis,Soto,Vega,1990-07-02,M,150101\n"
          + "MINSA-3,,Ana,Torres,Ramos,1985-03-14,F,150101\n"
          + ",,,,,,,\n";

  @Autowired private TestRestTemplate http;
  @Autowired private ReintentarPendientes reintentar;

  // ----- Ayudas

  private static HttpHeaders conRol(String rol) {
    HttpHeaders cabeceras = new HttpHeaders();
    if (rol != null) {
      cabeceras.setBearerAuth(TokenPrueba.de(SECRETO_JWT, rol));
    }
    return cabeceras;
  }

  private ResponseEntity<JsonNode> get(String ruta, String rol) {
    return http.exchange(ruta, HttpMethod.GET, new HttpEntity<>(conRol(rol)), JsonNode.class);
  }

  private ResponseEntity<JsonNode> importar(String csv, String fuente, String rol) {
    return importar(csv.getBytes(StandardCharsets.UTF_8), fuente, rol);
  }

  private ResponseEntity<JsonNode> importar(byte[] csv, String fuente, String rol) {
    HttpHeaders cabeceras = conRol(rol);
    cabeceras.setContentType(MediaType.MULTIPART_FORM_DATA);
    MultiValueMap<String, Object> cuerpo = new LinkedMultiValueMap<>();
    cuerpo.add(
        "archivo",
        new ByteArrayResource(csv) {
          @Override
          public String getFilename() {
            return "datos.csv";
          }
        });
    if (fuente != null) {
      cuerpo.add("fuente", fuente);
    }
    return http.exchange(
        "/api/v1/importaciones", HttpMethod.POST, new HttpEntity<>(cuerpo, cabeceras), JsonNode.class);
  }

  // ----- Importar

  @Test
  void importarUnCsvConsolidaLasPersonasYDevuelve201() {
    ResponseEntity<JsonNode> respuesta = importar(MINSA_CON_DUPLICADO, null, "operador");

    assertThat(respuesta.getStatusCode()).isEqualTo(HttpStatus.CREATED);
    JsonNode i = respuesta.getBody();
    assertThat(respuesta.getHeaders().getLocation().getPath())
        .isEqualTo("/api/v1/importaciones/" + i.path("id").asText());
    assertThat(i.path("fuente").asText()).isEqualTo("MINSA");
    assertThat(i.path("estado").asText()).isEqualTo("completada");
    assertThat(i.path("registros_leidos").asInt()).isEqualTo(4);
    assertThat(i.path("registros_invalidos").asInt()).isEqualTo(1);
    assertThat(i.path("ciudadanos_nuevos").asInt()).isEqualTo(2);
    assertThat(i.path("duplicados_fusionados").asInt()).isEqualTo(1);
    assertThat(i.path("completada_en").isNull()).isFalse();
    assertThat(i.path("errores")).hasSize(1);
    assertThat(i.path("errores").get(0).path("fila").asInt()).isEqualTo(5);
    assertThat(i.path("errores").get(0).path("detalle").asText()).doesNotContain("Ana");

    ResponseEntity<String> metrics = http.getForEntity("/metrics", String.class);
    assertThat(metrics.getBody())
        .contains("# TYPE padron_importacion_duration_seconds histogram")
        .contains("resultado=\"completada\"");
  }

  @Test
  void laFuenteSePuedeDeclararEnVezDeDetectarla() {
    ResponseEntity<JsonNode> respuesta = importar(MINSA_CON_DUPLICADO, "minsa", "operador");

    assertThat(respuesta.getStatusCode()).isEqualTo(HttpStatus.CREATED);
    assertThat(respuesta.getBody().path("fuente").asText()).isEqualTo("MINSA");
  }

  @Test
  void importarElMismoCsvDosVecesNoDuplicaPersonas() {
    importar(MINSA_CON_DUPLICADO, null, "operador");

    JsonNode segunda = importar(MINSA_CON_DUPLICADO, null, "operador").getBody();

    assertThat(segunda.path("ciudadanos_nuevos").asInt()).isZero();
    assertThat(segunda.path("duplicados_fusionados").asInt()).isEqualTo(3);
    assertThat(get("/api/v1/calidad-datos", "autoridad").getBody().path("ciudadanos_unicos").asInt())
        .isEqualTo(2);
  }

  @Test
  void importarExigeElRolOperador() {
    assertThat(importar(MINSA_CON_DUPLICADO, null, null).getStatusCode())
        .isEqualTo(HttpStatus.UNAUTHORIZED);
    ResponseEntity<JsonNode> prohibido = importar(MINSA_CON_DUPLICADO, null, "funcionario");
    assertThat(prohibido.getStatusCode()).isEqualTo(HttpStatus.FORBIDDEN);
    assertThat(prohibido.getBody().path("detail").asText()).contains("operador");
    assertThat(prohibido.getBody().path("trace_id").asText()).hasSize(32);
  }

  @Test
  void unArchivoSinLasColumnasDeLaFuenteEs422() {
    ResponseEntity<JsonNode> respuesta = importar("a,b\n1,2\n", "MINSA", "operador");

    assertThat(respuesta.getStatusCode()).isEqualTo(HttpStatus.UNPROCESSABLE_ENTITY);
    assertThat(respuesta.getHeaders().getContentType().toString())
        .startsWith("application/problem+json");
    assertThat(respuesta.getBody().path("errors").get(0).path("pointer").asText())
        .isEqualTo("#/archivo");
  }

  @Test
  void unArchivoVacioEs422() {
    assertThat(importar("", null, "operador").getStatusCode())
        .isEqualTo(HttpStatus.UNPROCESSABLE_ENTITY);
  }

  @Test
  void unaFuenteDesconocidaEs422() {
    ResponseEntity<JsonNode> respuesta = importar(MINSA_CON_DUPLICADO, "RENIEC", "operador");

    assertThat(respuesta.getStatusCode()).isEqualTo(HttpStatus.UNPROCESSABLE_ENTITY);
    assertThat(respuesta.getBody().path("errors").get(0).path("pointer").asText())
        .isEqualTo("#/fuente");
  }

  @Test
  void sinElCampoArchivoEs400() {
    HttpHeaders cabeceras = conRol("operador");
    cabeceras.setContentType(MediaType.MULTIPART_FORM_DATA);
    MultiValueMap<String, Object> cuerpo = new LinkedMultiValueMap<>();
    cuerpo.add("fuente", "MINSA");

    ResponseEntity<JsonNode> respuesta =
        http.exchange(
            "/api/v1/importaciones",
            HttpMethod.POST,
            new HttpEntity<>(cuerpo, cabeceras),
            JsonNode.class);

    assertThat(respuesta.getStatusCode()).isEqualTo(HttpStatus.BAD_REQUEST);
  }

  @Test
  void unCuerpoQueNoEsMultipartEs415() {
    HttpHeaders cabeceras = conRol("operador");
    cabeceras.setContentType(MediaType.APPLICATION_JSON);

    ResponseEntity<JsonNode> respuesta =
        http.exchange(
            "/api/v1/importaciones",
            HttpMethod.POST,
            new HttpEntity<>("{}", cabeceras),
            JsonNode.class);

    assertThat(respuesta.getStatusCode()).isEqualTo(HttpStatus.UNSUPPORTED_MEDIA_TYPE);
  }

  // ----- Motor caído

  @Test
  void siElMotorNoRespondeLaImportacionQuedaPendienteYSeConsolidaCuandoVuelve() {
    String sinDni =
        CABECERA_MINSA
            + "MINSA-1,,Ana,Torres,Ramos,1985-03-14,F,150101\n"
            + "MINSA-2,,Ana,Torres,Ramos,1985-03-14,F,150101\n";
    MOTOR.fallarCon(503);

    ResponseEntity<JsonNode> respuesta = importar(sinDni, null, "operador");

    assertThat(respuesta.getStatusCode()).isEqualTo(HttpStatus.ACCEPTED);
    JsonNode pendiente = respuesta.getBody();
    assertThat(pendiente.path("estado").asText()).isEqualTo("pendiente");
    assertThat(pendiente.path("completada_en").isNull()).isTrue();
    assertThat(pendiente.path("registros_leidos").asInt()).isEqualTo(2);
    String id = pendiente.path("id").asText();
    JsonNode calidad = get("/api/v1/calidad-datos", "autoridad").getBody();
    assertThat(calidad.path("importaciones_pendientes").asInt()).isEqualTo(1);
    assertThat(calidad.path("ciudadanos_unicos").asInt()).isZero();
    assertThat(calidad.path("registros_importados").asInt()).isEqualTo(2);

    // Mientras el motor sigue caído, el reintento no consolida nada.
    assertThat(reintentar.ejecutar()).isZero();
    assertThat(get("/api/v1/importaciones/" + id, "operador").getBody().path("estado").asText())
        .isEqualTo("pendiente");

    MOTOR.recuperar();
    assertThat(reintentar.ejecutar()).isEqualTo(1);

    JsonNode completada = get("/api/v1/importaciones/" + id, "operador").getBody();
    assertThat(completada.path("estado").asText()).isEqualTo("completada");
    assertThat(completada.path("ciudadanos_nuevos").asInt()).isEqualTo(1);
    assertThat(completada.path("duplicados_fusionados").asInt()).isEqualTo(1);
    assertThat(get("/api/v1/calidad-datos", "autoridad").getBody().path("importaciones_pendientes").asInt())
        .isZero();
  }

  @Test
  void conDniNoHaceFaltaElMotor() {
    MOTOR.fallarCon(503);

    ResponseEntity<JsonNode> respuesta =
        importar(
            CABECERA_MINSA
                + "MINSA-1,42388604,Ana,Torres,Ramos,1985-03-14,F,150101\n"
                + "MINSA-2,10000001,Luis,Soto,Vega,1990-07-02,M,150101\n",
            null,
            "operador");

    assertThat(respuesta.getStatusCode()).isEqualTo(HttpStatus.CREATED);
  }

  // ----- Consultas

  @Test
  void unCiudadanoSeConsultaPorIdYPorDniConSuLinaje() {
    importar(MINSA_CON_DUPLICADO, null, "operador");

    ResponseEntity<JsonNode> porDni = get("/api/v1/ciudadanos?dni=42388604", "funcionario");

    assertThat(porDni.getStatusCode()).isEqualTo(HttpStatus.OK);
    JsonNode ana = porDni.getBody();
    assertThat(ana.path("dni").asText()).isEqualTo("42388604");
    assertThat(ana.path("nombres").asText()).isEqualToIgnoringCase("Ana");
    assertThat(ana.path("apellido_paterno").asText()).isEqualToIgnoringCase("Torres");
    assertThat(ana.path("fecha_nacimiento").asText()).isEqualTo("1985-03-14");
    assertThat(ana.path("fuentes")).hasSize(2);
    assertThat(ana.path("fuentes").get(0).path("codigo_origen").asText()).isEqualTo("MINSA-1");
    assertThat(ana.path("fuentes").get(0).path("datos").path("dni").asText())
        .isEqualTo("42388604");
    assertThat(ana.path("fuentes").get(1).path("codigo_origen").asText()).isEqualTo("MINSA-3");

    ResponseEntity<JsonNode> porId = get("/api/v1/ciudadanos/" + ana.path("id").asText(), "autoridad");
    assertThat(porId.getStatusCode()).isEqualTo(HttpStatus.OK);
    assertThat(porId.getBody()).isEqualTo(ana);
  }

  @Test
  void consultarUnCiudadanoQueNoExisteEs404() {
    ResponseEntity<JsonNode> porId =
        get("/api/v1/ciudadanos/6f1c2a52-4f0e-4a37-9d7e-0b1e7a3f9c11", "operador");
    ResponseEntity<JsonNode> porDni = get("/api/v1/ciudadanos?dni=99999999", "operador");

    assertThat(porId.getStatusCode()).isEqualTo(HttpStatus.NOT_FOUND);
    assertThat(porId.getBody().path("trace_id").asText()).hasSize(32);
    assertThat(porDni.getStatusCode()).isEqualTo(HttpStatus.NOT_FOUND);
    assertThat(porDni.getBody().path("detail").asText()).doesNotContain("99999999");
  }

  @Test
  void losParametrosMalFormadosDan400() {
    assertThat(get("/api/v1/ciudadanos?dni=123", "operador").getStatusCode())
        .isEqualTo(HttpStatus.BAD_REQUEST);
    assertThat(get("/api/v1/ciudadanos?dni=abcdefgh", "operador").getStatusCode())
        .isEqualTo(HttpStatus.BAD_REQUEST);
    assertThat(get("/api/v1/ciudadanos", "operador").getStatusCode())
        .isEqualTo(HttpStatus.BAD_REQUEST);
    assertThat(get("/api/v1/ciudadanos/no-es-un-uuid", "operador").getStatusCode())
        .isEqualTo(HttpStatus.BAD_REQUEST);
    assertThat(get("/api/v1/importaciones/no-es-un-uuid", "operador").getStatusCode())
        .isEqualTo(HttpStatus.BAD_REQUEST);
  }

  @Test
  void consultarExigeUnTokenValido() {
    assertThat(get("/api/v1/ciudadanos?dni=42388604", null).getStatusCode())
        .isEqualTo(HttpStatus.UNAUTHORIZED);
    assertThat(get("/api/v1/calidad-datos", null).getStatusCode())
        .isEqualTo(HttpStatus.UNAUTHORIZED);
    assertThat(get("/api/v1/productores", null).getStatusCode())
        .isEqualTo(HttpStatus.UNAUTHORIZED);
    assertThat(get("/api/v1/importaciones/6f1c2a52-4f0e-4a37-9d7e-0b1e7a3f9c11", null).getStatusCode())
        .isEqualTo(HttpStatus.UNAUTHORIZED);
  }

  @Test
  void unaImportacionQueNoExisteEs404() {
    assertThat(
            get("/api/v1/importaciones/6f1c2a52-4f0e-4a37-9d7e-0b1e7a3f9c11", "operador")
                .getStatusCode())
        .isEqualTo(HttpStatus.NOT_FOUND);
  }

  // ----- Productores

  private void importarProductores() {
    ResponseEntity<JsonNode> respuesta =
        importar(
            CABECERA_MINAGRI
                + "MINAGRI-1;42388604;TORRES RAMOS;ANA;14/03/1985;PUNO;PUNO;PUNO;FRESA;1,5;"
                + "987654321;ana@ejemplo.pe\n"
                + "MINAGRI-2;10000001;SOTO VEGA;LUIS;02/07/1990;PUNO;PUNO;PUNO;Fresa;2;;"
                + "luis@ejemplo.pe\n"
                + "MINAGRI-3;10000002;GARCIA LEON;MARIA;01/01/1980;CUSCO;CUSCO;CUSCO;MAÍZ;3;"
                + "987654322;\n"
                + "MINAGRI-4;10000003;DIAZ PAZ;JOSE;05/05/1975;CUSCO;CUSCO;CUSCO;MAÍZ;4;;"
                + "jose@ejemplo.pe\n",
            null,
            "operador");
    assertThat(respuesta.getStatusCode()).isEqualTo(HttpStatus.CREATED);
  }

  @Test
  void losProductoresSeFiltranPorCultivoYRegionSinDistinguirMayusculasNiTildes() {
    importarProductores();

    JsonNode fresaPuno = get("/api/v1/productores?cultivo=FRESA&region=puno", "funcionario").getBody();
    JsonNode maiz = get("/api/v1/productores?cultivo=maiz", "funcionario").getBody();
    JsonNode dosRegiones = get("/api/v1/productores?region=Puno,Cusco", "funcionario").getBody();

    assertThat(fresaPuno.path("total").asInt()).isEqualTo(2);
    assertThat(fresaPuno.path("pagina").asInt()).isEqualTo(1);
    assertThat(fresaPuno.path("tamano").asInt()).isEqualTo(50);
    JsonNode primero = fresaPuno.path("items").get(0);
    assertThat(primero.path("id").asText()).isEqualTo(primero.path("ciudadano_id").asText());
    assertThat(primero.path("cultivo").asText()).isEqualTo("fresa");
    assertThat(primero.path("region").asText()).isEqualTo("PUNO");
    assertThat(primero.path("correo").asText()).endsWith("@ejemplo.pe");
    // Solo los que tienen correo: María no, José sí.
    assertThat(maiz.path("total").asInt()).isEqualTo(1);
    assertThat(maiz.path("items").get(0).path("correo").asText()).isEqualTo("jose@ejemplo.pe");
    assertThat(dosRegiones.path("total").asInt()).isEqualTo(3);
  }

  @Test
  void losProductoresSePaginan() {
    importarProductores();

    JsonNode segunda =
        get("/api/v1/productores?cultivo=fresa&region=PUNO&pagina=2&tamano=1", "operador").getBody();
    JsonNode fueraDeRango =
        get("/api/v1/productores?cultivo=fresa&pagina=9&tamano=1", "operador").getBody();

    assertThat(segunda.path("items")).hasSize(1);
    assertThat(segunda.path("total").asInt()).isEqualTo(2);
    assertThat(segunda.path("pagina").asInt()).isEqualTo(2);
    assertThat(fueraDeRango.path("items")).isEmpty();
    assertThat(fueraDeRango.path("total").asInt()).isEqualTo(2);
  }

  @Test
  void sinResultadosDevuelveUnaListaVacia() {
    ResponseEntity<JsonNode> respuesta = get("/api/v1/productores?cultivo=quinua", "operador");

    assertThat(respuesta.getStatusCode()).isEqualTo(HttpStatus.OK);
    assertThat(respuesta.getBody().path("items")).isEmpty();
    assertThat(respuesta.getBody().path("total").asInt()).isZero();
  }

  @Test
  void laRutaInternaDeNotificacionesNoPideTokenYDaLoMismo() {
    importarProductores();

    ResponseEntity<JsonNode> respuesta =
        get("/productores?cultivo=fresa&region=PUNO&pagina=1&tamano=1", null);

    assertThat(respuesta.getStatusCode()).isEqualTo(HttpStatus.OK);
    assertThat(respuesta.getBody().path("items")).hasSize(1);
    assertThat(respuesta.getBody().path("total").asInt()).isEqualTo(2);
    assertThat(respuesta.getBody().path("items").get(0).fieldNames())
        .toIterable()
        .contains("id", "cultivo", "region", "correo");
  }

  @Test
  void losParametrosDeLaListaDeProductoresSeValidan() {
    for (String consulta :
        List.of(
            "tamano=0",
            "tamano=501",
            "pagina=0",
            "pagina=abc",
            "tamano=abc",
            "cultivo=" + "x".repeat(61),
            "region=" + "x".repeat(201))) {
      assertThat(get("/api/v1/productores?" + consulta, "operador").getStatusCode())
          .as(consulta)
          .isEqualTo(HttpStatus.BAD_REQUEST);
      assertThat(get("/productores?" + consulta, null).getStatusCode())
          .as(consulta)
          .isEqualTo(HttpStatus.BAD_REQUEST);
    }
  }

  // ----- Calidad

  @Test
  void elReporteDeCalidadCuentaDuplicadosEInconsistencias() {
    importar(MINSA_CON_DUPLICADO, null, "operador");

    JsonNode reporte = get("/api/v1/calidad-datos", "autoridad").getBody();

    assertThat(reporte.path("registros_importados").asInt()).isEqualTo(3);
    assertThat(reporte.path("ciudadanos_unicos").asInt()).isEqualTo(2);
    assertThat(reporte.path("duplicados").asInt()).isEqualTo(1);
    assertThat(reporte.path("importaciones_pendientes").asInt()).isZero();
    assertThat(reporte.path("inconsistencias").path("total").asInt()).isEqualTo(1);
    assertThat(reporte.path("inconsistencias").path("por_tipo").path("dni_faltante").asInt())
        .isEqualTo(1);
    assertThat(reporte.path("completitud").asDouble()).isBetween(0.0, 100.0);
    assertThat(reporte.path("completitud_por_campo").path("nombres").asDouble()).isEqualTo(100.0);
    assertThat(reporte.path("por_fuente")).hasSize(1);
    assertThat(reporte.path("por_fuente").get(0).path("fuente").asText()).isEqualTo("MINSA");
    assertThat(reporte.path("por_fuente").get(0).path("registros").asInt()).isEqualTo(3);
    assertThat(reporte.path("generado_en").asText()).isNotBlank();
  }

  // ----- Los archivos de muestra del generador

  @Test
  void lasTresFuentesDeLaMuestraSeImportanSinRechazos() throws Exception {
    Path muestra = Path.of("..", "..", "data", "generador", "muestra");
    int registros = 0;
    for (String archivo :
        List.of("minsa_pacientes.csv", "minagri_productores.csv", "produce_administrados.csv")) {
      // Los bytes tal cual: el CSV de PRODUCE viene en ISO-8859-1, no en UTF-8.
      byte[] csv = Files.readAllBytes(muestra.resolve(archivo));
      ResponseEntity<JsonNode> respuesta = importar(csv, null, "operador");

      assertThat(respuesta.getStatusCode()).as(archivo).isEqualTo(HttpStatus.CREATED);
      assertThat(respuesta.getBody().path("registros_invalidos").asInt()).as(archivo).isZero();
      registros += respuesta.getBody().path("registros_leidos").asInt();
    }

    JsonNode reporte = get("/api/v1/calidad-datos", "autoridad").getBody();
    assertThat(reporte.path("registros_importados").asInt()).isEqualTo(registros);
    assertThat(reporte.path("ciudadanos_unicos").asInt()).isLessThan(registros);
    assertThat(reporte.path("ciudadanos_unicos").asInt() + reporte.path("duplicados").asInt())
        .isEqualTo(registros);
    assertThat(reporte.path("por_fuente")).hasSize(3);
  }
}
