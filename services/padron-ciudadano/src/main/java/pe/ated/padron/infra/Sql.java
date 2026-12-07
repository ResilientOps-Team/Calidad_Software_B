package pe.ated.padron.infra;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.UUID;

/** Conversiones entre los tipos de Java y los de SQL que se repiten en los repositorios. */
final class Sql {

  private Sql() {}

  /** Un instante como valor de una columna {@code TIMESTAMPTZ}. */
  static OffsetDateTime marca(Instant instante) {
    return instante == null ? null : OffsetDateTime.ofInstant(instante, ZoneOffset.UTC);
  }

  static Instant instante(ResultSet rs, String columna) throws SQLException {
    OffsetDateTime marca = rs.getObject(columna, OffsetDateTime.class);
    return marca == null ? null : marca.toInstant();
  }

  static UUID uuid(ResultSet rs, String columna) throws SQLException {
    return rs.getObject(columna, UUID.class);
  }
}
