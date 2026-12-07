package pe.ated.padron.infra;

import java.sql.Array;
import java.sql.Connection;
import java.sql.Date;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Types;
import java.time.Instant;
import java.time.LocalDate;
import java.util.Collection;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.jdbc.core.JdbcTemplate;
import pe.ated.padron.application.puertos.CiudadanosRepositorio;
import pe.ated.padron.domain.Ciudadano;
import pe.ated.padron.domain.CiudadanoGuardado;
import pe.ated.padron.domain.DniDuplicadoException;

/** Personas en la tabla {@code ciudadanos}. */
public final class JdbcCiudadanos implements CiudadanosRepositorio {

  private static final String COLUMNAS =
      "id, dni, nombres, apellido_paterno, apellido_materno, fecha_nacimiento, ubigeo, creado_en";

  /** Filas por lote al guardar muchas personas. */
  static final int TAMANO_LOTE = 1_000;

  private final JdbcTemplate jdbc;

  public JdbcCiudadanos(JdbcTemplate jdbc) {
    this.jdbc = jdbc;
  }

  @Override
  public void crearTodas(List<Ciudadano> nuevas, Instant creadoEn) {
    try {
      jdbc.batchUpdate(
          "INSERT INTO ciudadanos (" + COLUMNAS + ") VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
          nuevas,
          TAMANO_LOTE,
          (ps, c) -> {
            ps.setObject(1, c.id());
            ps.setString(2, c.dni());
            ps.setString(3, c.nombres());
            ps.setString(4, c.apellidoPaterno());
            ps.setString(5, c.apellidoMaterno());
            ps.setObject(6, c.fechaNacimiento(), Types.DATE);
            ps.setString(7, c.ubigeo());
            ps.setObject(8, Sql.marca(creadoEn));
          });
    } catch (DuplicateKeyException e) {
      throw new DniDuplicadoException(e);
    }
  }

  @Override
  public void actualizar(Ciudadano c) {
    try {
      jdbc.update(
          "UPDATE ciudadanos SET dni = ?, nombres = ?, apellido_paterno = ?, "
              + "apellido_materno = ?, fecha_nacimiento = ?, ubigeo = ? WHERE id = ?",
          c.dni(),
          c.nombres(),
          c.apellidoPaterno(),
          c.apellidoMaterno(),
          c.fechaNacimiento(),
          c.ubigeo(),
          c.id());
    } catch (DuplicateKeyException e) {
      throw new DniDuplicadoException(e);
    }
  }

  @Override
  public Optional<CiudadanoGuardado> buscar(UUID id) {
    return jdbc
        .query("SELECT " + COLUMNAS + " FROM ciudadanos WHERE id = ?", this::guardado, id)
        .stream()
        .findFirst();
  }

  @Override
  public Optional<CiudadanoGuardado> buscarPorDni(String dni) {
    return jdbc
        .query("SELECT " + COLUMNAS + " FROM ciudadanos WHERE dni = ?", this::guardado, dni)
        .stream()
        .findFirst();
  }

  @Override
  public List<Ciudadano> candidatos(
      Collection<String> dnis, Collection<LocalDate> fechasDeNacimiento) {
    if (dnis.isEmpty() && fechasDeNacimiento.isEmpty()) {
      return List.of();
    }
    return jdbc.query(
        con -> {
          PreparedStatement ps =
              con.prepareStatement(
                  "SELECT "
                      + COLUMNAS
                      + " FROM ciudadanos WHERE dni = ANY (?) OR fecha_nacimiento = ANY (?) "
                      + "ORDER BY creado_en, id");
          ps.setArray(1, arreglo(con, "text", dnis.toArray(String[]::new)));
          ps.setArray(
              2,
              arreglo(
                  con,
                  "date",
                  fechasDeNacimiento.stream().map(Date::valueOf).toArray(Date[]::new)));
          return ps;
        },
        (rs, n) -> guardado(rs, n).ciudadano());
  }

  private static Array arreglo(Connection con, String tipo, Object[] valores) throws SQLException {
    return con.createArrayOf(tipo, valores);
  }

  private CiudadanoGuardado guardado(ResultSet rs, int numero) throws SQLException {
    Ciudadano ciudadano =
        new Ciudadano(
            Sql.uuid(rs, "id"),
            rs.getString("dni"),
            rs.getString("nombres"),
            rs.getString("apellido_paterno"),
            rs.getString("apellido_materno"),
            rs.getObject("fecha_nacimiento", LocalDate.class),
            rs.getString("ubigeo"));
    return new CiudadanoGuardado(ciudadano, Sql.instante(rs, "creado_en"));
  }
}
