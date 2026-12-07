package pe.ated.padron.infra;

import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import org.springframework.jdbc.core.JdbcTemplate;
import pe.ated.padron.application.puertos.CalidadRepositorio;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.ReporteCalidad;
import pe.ated.padron.domain.ReporteCalidad.PorFuente;

/** El reporte de calidad, calculado con agregados sobre lo guardado. */
public final class JdbcCalidad implements CalidadRepositorio {

  /** Los campos de identidad: la completitud mide cuántos de ellos tienen valor. */
  private static final List<String> CAMPOS =
      List.of("dni", "nombres", "apellido_paterno", "apellido_materno", "fecha_nacimiento", "ubigeo");

  /** {@code count(campo)} de cada campo de identidad: las filas con valor, una columna por campo. */
  private static final String CON_VALOR =
      String.join(", ", CAMPOS.stream().map(c -> "count(" + c + ") AS " + c).toList());

  /** Suma de los campos con valor de una fila (para el promedio por fuente y global). */
  private static final String LLENOS =
      String.join(" + ", CAMPOS.stream().map(c -> "count(" + c + ")").toList());

  private final JdbcTemplate jdbc;

  public JdbcCalidad(JdbcTemplate jdbc) {
    this.jdbc = jdbc;
  }

  @Override
  public ReporteCalidad generar(Instant ahora) {
    long registros = contar("SELECT count(*) FROM registros_fuente");
    long consolidados = contar("SELECT count(*) FROM registros_fuente WHERE ciudadano_id IS NOT NULL");
    long ciudadanos = contar("SELECT count(*) FROM ciudadanos");
    long pendientes = contar("SELECT count(*) FROM importaciones WHERE estado = 'pendiente'");
    long conInconsistencias =
        contar("SELECT count(*) FROM registros_fuente WHERE array_length(inconsistencias, 1) > 0");

    Map<String, Long> porTipo = new TreeMap<>();
    jdbc.query(
        "SELECT tipo, count(*) AS n FROM "
            + "(SELECT unnest(inconsistencias) AS tipo FROM registros_fuente) AS t GROUP BY tipo",
        rs -> {
          porTipo.put(rs.getString("tipo"), rs.getLong("n"));
        });

    Map<String, Long> conValor = new LinkedHashMap<>();
    if (registros > 0) {
      jdbc.query(
          "SELECT " + CON_VALOR + " FROM registros_fuente",
          rs -> {
            for (String campo : CAMPOS) {
              conValor.put(campo, rs.getLong(campo));
            }
          });
    }
    Map<String, Double> porCampo = new LinkedHashMap<>();
    conValor.forEach((campo, n) -> porCampo.put(campo, porcentaje(n, registros)));
    long llenos = conValor.values().stream().mapToLong(Long::longValue).sum();

    return new ReporteCalidad(
        ahora,
        registros,
        ciudadanos,
        Math.max(0, consolidados - ciudadanos),
        conInconsistencias,
        porTipo,
        porcentaje(llenos, registros * CAMPOS.size()),
        porCampo,
        porFuente(),
        pendientes);
  }

  private List<PorFuente> porFuente() {
    Map<Fuente, PorFuente> filas = new LinkedHashMap<>();
    jdbc.query(
        "SELECT fuente, count(*) AS registros, (" + LLENOS + ") AS llenos "
            + "FROM registros_fuente GROUP BY fuente",
        rs -> {
          Fuente fuente = Fuente.valueOf(rs.getString("fuente"));
          long registros = rs.getLong("registros");
          filas.put(
              fuente,
              new PorFuente(
                  fuente, registros, porcentaje(rs.getLong("llenos"), registros * CAMPOS.size())));
        });
    // En el orden fijo de las fuentes, no en el que devuelva la base.
    List<PorFuente> ordenadas = new ArrayList<>();
    for (Fuente fuente : Fuente.values()) {
      if (filas.containsKey(fuente)) {
        ordenadas.add(filas.get(fuente));
      }
    }
    return ordenadas;
  }

  private long contar(String sql) {
    Long n = jdbc.queryForObject(sql, Long.class);
    return n == null ? 0 : n;
  }

  private static double porcentaje(long parte, long total) {
    return total == 0 ? 0 : redondear(100.0 * parte / total);
  }

  /** Un decimal, como en los ejemplos del contrato. */
  private static double redondear(double valor) {
    return Math.round(valor * 10) / 10.0;
  }
}
