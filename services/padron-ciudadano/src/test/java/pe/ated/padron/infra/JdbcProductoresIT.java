package pe.ated.padron.infra;

import static org.assertj.core.api.Assertions.assertThat;

import java.math.BigDecimal;
import java.time.Duration;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import pe.ated.padron.application.puertos.CiudadanosRepositorio;
import pe.ated.padron.application.puertos.ProductoresRepositorio;
import pe.ated.padron.domain.Ciudadano;
import pe.ated.padron.domain.Claves;
import pe.ated.padron.domain.DatosProductor;
import pe.ated.padron.domain.PaginaProductores;
import pe.ated.padron.domain.PaginaProductores.Productor;

class JdbcProductoresIT extends BaseDeDatosIT {

  @Autowired private ProductoresRepositorio productores;
  @Autowired private CiudadanosRepositorio ciudadanos;

  private UUID persona(String dni, String nombres) {
    Ciudadano ciudadano = Datos.ciudadano(dni, nombres, "TORRES", Datos.NACIMIENTO);
    ciudadanos.crear(ciudadano, Datos.AHORA);
    return ciudadano.id();
  }

  private static DatosProductor datos(String cultivo, String region, String correo) {
    return new DatosProductor(cultivo, region, new BigDecimal("3.25"), "987654321", correo);
  }

  @Test
  void guardaUnProductorYLoEncuentra() {
    UUID ana = persona("42388604", "ANA");

    productores.guardar(ana, datos("maiz", "LIMA", "ana@example.org"));

    PaginaProductores pagina = productores.buscar("maiz", List.of("LIMA"), 1, 10);
    assertThat(pagina.total()).isEqualTo(1);
    assertThat(pagina.items())
        .containsExactly(
            new Productor(ana, "maiz", "LIMA", "ana@example.org", new BigDecimal("3.25")));
  }

  @Test
  void guardarOtraVezReemplazaLosDatos() {
    UUID ana = persona("42388604", "ANA");
    productores.guardar(ana, datos("maiz", "LIMA", "ana@example.org"));

    productores.guardar(ana, datos("papa", "CUSCO", "ana.nueva@example.org"));

    assertThat(productores.buscar(null, List.of(), 1, 10).items())
        .extracting(Productor::cultivo, Productor::region, Productor::correo)
        .containsExactly(org.assertj.core.groups.Tuple.tuple("papa", "CUSCO", "ana.nueva@example.org"));
  }

  @Test
  void soloSeListanLosProductoresConCorreo() {
    productores.guardar(persona("42388604", "ANA"), datos("maiz", "LIMA", "ana@example.org"));
    productores.guardar(persona("10000001", "LUIS"), datos("maiz", "LIMA", null));

    PaginaProductores pagina = productores.buscar("maiz", List.of("LIMA"), 1, 10);

    assertThat(pagina.total()).isEqualTo(1);
    assertThat(pagina.items()).hasSize(1);
  }

  @Test
  void filtraPorCultivoYPorRegionPorSeparado() {
    productores.guardar(persona("10000001", "A"), datos("maiz", "LIMA", "a@example.org"));
    productores.guardar(persona("10000002", "B"), datos("maiz", "CUSCO", "b@example.org"));
    productores.guardar(persona("10000003", "C"), datos("papa", "CUSCO", "c@example.org"));

    assertThat(productores.buscar("maiz", List.of(), 1, 10).total()).isEqualTo(2);
    assertThat(productores.buscar(null, List.of("CUSCO"), 1, 10).total()).isEqualTo(2);
    assertThat(productores.buscar("maiz", List.of("CUSCO"), 1, 10).total()).isEqualTo(1);
    assertThat(productores.buscar(null, List.of(), 1, 10).total()).isEqualTo(3);
    assertThat(productores.buscar("arroz", List.of(), 1, 10).items()).isEmpty();
  }

  @Test
  void paginaConUnOrdenEstableSinRepetirNiOmitir() {
    for (int i = 1; i <= 7; i++) {
      productores.guardar(
          persona("2000000" + i, "P" + i), datos("maiz", "LIMA", "p" + i + "@example.org"));
    }

    PaginaProductores primera = productores.buscar("maiz", List.of("LIMA"), 1, 3);
    PaginaProductores segunda = productores.buscar("maiz", List.of("LIMA"), 2, 3);
    PaginaProductores tercera = productores.buscar("maiz", List.of("LIMA"), 3, 3);
    PaginaProductores cuarta = productores.buscar("maiz", List.of("LIMA"), 4, 3);

    assertThat(primera.total()).isEqualTo(7);
    assertThat(primera.pagina()).isEqualTo(1);
    assertThat(primera.tamano()).isEqualTo(3);
    assertThat(primera.items()).hasSize(3);
    assertThat(segunda.items()).hasSize(3);
    assertThat(tercera.items()).hasSize(1);
    assertThat(cuarta.items()).isEmpty();
    assertThat(
            java.util.stream.Stream.of(primera, segunda, tercera)
                .flatMap(p -> p.items().stream())
                .map(Productor::ciudadanoId)
                .distinct())
        .hasSize(7);
  }

  @Test
  void unDatoQueFaltaNoBorraElQueYaSeConocia() {
    UUID ana = persona("42388604", "ANA");
    productores.guardar(
        ana, new DatosProductor("maiz", "LIMA", new BigDecimal("3.25"), "987654321", "ana@example.org"));

    productores.guardar(ana, new DatosProductor("papa", "CUSCO", null, null, null));

    assertThat(productores.buscar(null, List.of(), 1, 10).items())
        .containsExactly(
            new Productor(ana, "papa", "CUSCO", "ana@example.org", new BigDecimal("3.25")));
  }

  @Test
  void guardaMuchosProductoresDeUnaVezYActualizaLosQueYaEstaban() {
    java.util.Map<UUID, DatosProductor> tanda = new java.util.LinkedHashMap<>();
    for (int i = 0; i < 1_500; i++) {
      tanda.put(
          persona("%08d".formatted(40_000_000 + i), "P" + i),
          datos("maiz", "LIMA", "p" + i + "@example.org"));
    }
    productores.guardarTodos(tanda);
    assertThat(productores.buscar("maiz", List.of("LIMA"), 1, 10).total()).isEqualTo(1_500);

    UUID primero = tanda.keySet().iterator().next();
    productores.guardarTodos(java.util.Map.of(primero, datos("papa", "CUSCO", null)));

    assertThat(productores.buscar("maiz", List.of("LIMA"), 1, 10).total()).isEqualTo(1_499);
    assertThat(productores.buscar("papa", List.of("CUSCO"), 1, 10).items())
        .extracting(Productor::correo)
        .containsExactly("p0@example.org");
  }

  @Test
  void filtraPorVariasRegionesALaVez() {
    productores.guardar(persona("10000001", "A"), datos("maiz", "LIMA", "a@example.org"));
    productores.guardar(persona("10000002", "B"), datos("maiz", "CUSCO", "b@example.org"));
    productores.guardar(persona("10000003", "C"), datos("maiz", "PUNO", "c@example.org"));

    assertThat(productores.buscar("maiz", List.of("LIMA", "PUNO"), 1, 10).total()).isEqualTo(2);
  }

  @Test
  void elCultivoSeFiltraSinTildesNiMayusculas() {
    productores.guardar(persona("10000001", "A"), datos("Maíz", "LIMA", "a@example.org"));

    PaginaProductores pagina = productores.buscar(Claves.cultivo("MAIZ"), List.of(), 1, 10);

    assertThat(pagina.total()).isEqualTo(1);
    assertThat(pagina.items().get(0).cultivo()).isEqualTo("Maíz");
  }

  /** Notificaciones pide listas por cultivo y región: con 100 000 productores, en menos de 1 s. */
  @Test
  void consultarUnaListaEntreCienMilProductoresTardaMenosDeUnSegundo() {
    // Identificadores deterministas para sembrar las dos tablas sin cruzarlas: 35 combinaciones de
    // cultivo y región, unas 2 900 productores en cada una.
    String id = "('00000000-0000-4000-8000-' || lpad(g::TEXT, 12, '0'))::UUID";
    jdbc.execute(
        "INSERT INTO ciudadanos (id, nombres, apellido_paterno, creado_en) SELECT "
            + id
            + ", 'PERSONA ' || g, 'PRUEBA', now() FROM generate_series(1, 100000) AS g");
    String cultivo = "(ARRAY['maiz', 'papa', 'arroz', 'cafe', 'quinua'])[1 + g % 5]";
    jdbc.execute(
        "INSERT INTO productores (ciudadano_id, cultivo, cultivo_clave, region, correo, hectareas) "
            + "SELECT "
            + id
            + ", "
            + cultivo
            + ", "
            + cultivo
            + ", (ARRAY['LIMA', 'CUSCO', 'PUNO', 'JUNIN', 'PIURA', 'ICA', 'TACNA'])[1 + g % 7], "
            + "'p' || g || '@example.org', 2.5 FROM generate_series(1, 100000) AS g");
    // Calienta el pool y el plan de la consulta.
    productores.buscar("maiz", List.of("LIMA"), 1, 100);

    long inicio = System.nanoTime();
    PaginaProductores pagina = productores.buscar("maiz", List.of("LIMA"), 1, 100);
    Duration duracion = Duration.ofNanos(System.nanoTime() - inicio);

    assertThat(pagina.total()).isGreaterThan(1_000);
    assertThat(pagina.items()).hasSize(100);
    assertThat(duracion).isLessThan(Duration.ofSeconds(1));
  }
}
