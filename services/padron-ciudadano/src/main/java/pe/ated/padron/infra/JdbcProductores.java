package pe.ated.padron.infra;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import org.springframework.jdbc.core.JdbcTemplate;
import pe.ated.padron.application.puertos.ProductoresRepositorio;
import pe.ated.padron.domain.DatosProductor;
import pe.ated.padron.domain.PaginaProductores;
import pe.ated.padron.domain.PaginaProductores.Productor;

/** Productores agrarios en la tabla {@code productores}. */
public final class JdbcProductores implements ProductoresRepositorio {

  private final JdbcTemplate jdbc;

  public JdbcProductores(JdbcTemplate jdbc) {
    this.jdbc = jdbc;
  }

  @Override
  public void guardar(UUID ciudadanoId, DatosProductor p) {
    jdbc.update(
        "INSERT INTO productores (ciudadano_id, cultivo, region, correo, hectareas, celular) "
            + "VALUES (?, ?, ?, ?, ?, ?) "
            + "ON CONFLICT (ciudadano_id) DO UPDATE SET cultivo = excluded.cultivo, "
            + "region = excluded.region, correo = excluded.correo, "
            + "hectareas = excluded.hectareas, celular = excluded.celular",
        ciudadanoId,
        p.cultivo(),
        p.departamento(),
        p.correo(),
        p.hectareas(),
        p.celular());
  }

  @Override
  public PaginaProductores buscar(String cultivo, String region, int pagina, int tamano) {
    // Solo los que tienen correo: es lo único que sirve a notificaciones.
    StringBuilder donde = new StringBuilder(" WHERE correo IS NOT NULL");
    List<Object> filtros = new ArrayList<>();
    if (cultivo != null) {
      donde.append(" AND cultivo = ?");
      filtros.add(cultivo);
    }
    if (region != null) {
      donde.append(" AND region = ?");
      filtros.add(region);
    }

    Long total =
        jdbc.queryForObject(
            "SELECT count(*) FROM productores" + donde, Long.class, filtros.toArray());

    List<Object> paginado = new ArrayList<>(filtros);
    paginado.add(tamano);
    paginado.add((long) (pagina - 1) * tamano);
    List<Productor> items =
        jdbc.query(
            "SELECT ciudadano_id, cultivo, region, correo, hectareas FROM productores"
                + donde
                + " ORDER BY ciudadano_id LIMIT ? OFFSET ?",
            (rs, n) ->
                new Productor(
                    Sql.uuid(rs, "ciudadano_id"),
                    rs.getString("cultivo"),
                    rs.getString("region"),
                    rs.getString("correo"),
                    rs.getBigDecimal("hectareas")),
            paginado.toArray());
    return new PaginaProductores(items, total == null ? 0 : total, pagina, tamano);
  }
}
