package pe.ated.padron.infra;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.springframework.jdbc.core.JdbcTemplate;
import pe.ated.padron.application.puertos.ProductoresRepositorio;
import pe.ated.padron.domain.Claves;
import pe.ated.padron.domain.DatosProductor;
import pe.ated.padron.domain.PaginaProductores;
import pe.ated.padron.domain.PaginaProductores.Productor;

/** Productores agrarios en la tabla {@code productores}. */
public final class JdbcProductores implements ProductoresRepositorio {

  /** Filas por lote al guardar muchos productores. */
  static final int TAMANO_LOTE = 1_000;

  private final JdbcTemplate jdbc;

  public JdbcProductores(JdbcTemplate jdbc) {
    this.jdbc = jdbc;
  }

  @Override
  public void guardarTodos(Map<UUID, DatosProductor> porCiudadano) {
    jdbc.batchUpdate(
        "INSERT INTO productores "
            + "(ciudadano_id, cultivo, cultivo_clave, region, correo, hectareas, celular) "
            + "VALUES (?, ?, ?, ?, ?, ?, ?) "
            + "ON CONFLICT (ciudadano_id) DO UPDATE SET cultivo = excluded.cultivo, "
            + "cultivo_clave = excluded.cultivo_clave, region = excluded.region, "
            + "correo = COALESCE(excluded.correo, productores.correo), "
            + "hectareas = COALESCE(excluded.hectareas, productores.hectareas), "
            + "celular = COALESCE(excluded.celular, productores.celular)",
        List.copyOf(porCiudadano.entrySet()),
        TAMANO_LOTE,
        (ps, par) -> {
          DatosProductor p = par.getValue();
          ps.setObject(1, par.getKey());
          ps.setString(2, p.cultivo());
          ps.setString(3, Claves.cultivo(p.cultivo()));
          ps.setString(4, p.departamento());
          ps.setString(5, p.correo());
          ps.setBigDecimal(6, p.hectareas());
          ps.setString(7, p.celular());
        });
  }

  @Override
  public PaginaProductores buscar(
      String cultivoClave, List<String> regiones, int pagina, int tamano) {
    // Solo los que tienen correo: es lo único que sirve a notificaciones.
    StringBuilder donde = new StringBuilder(" WHERE correo IS NOT NULL");
    List<Object> filtros = new ArrayList<>();
    if (cultivoClave != null) {
      donde.append(" AND cultivo_clave = ?");
      filtros.add(cultivoClave);
    }
    if (!regiones.isEmpty()) {
      donde.append(" AND region IN (").append("?, ".repeat(regiones.size() - 1)).append("?)");
      filtros.addAll(regiones);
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
