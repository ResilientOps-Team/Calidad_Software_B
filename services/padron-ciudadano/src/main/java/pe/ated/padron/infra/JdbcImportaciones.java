package pe.ated.padron.infra;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.UncheckedIOException;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.jdbc.core.JdbcTemplate;
import pe.ated.padron.application.puertos.ImportacionesRepositorio;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Importacion;
import pe.ated.padron.domain.Importacion.ErrorFila;

/** Importaciones en la tabla {@code importaciones}. */
public final class JdbcImportaciones implements ImportacionesRepositorio {

  private static final String COLUMNAS =
      "id, fuente, estado, registros_leidos, registros_invalidos, ciudadanos_nuevos, "
          + "duplicados_fusionados, errores, creada_en, completada_en";

  private static final TypeReference<List<ErrorFila>> TIPO_ERRORES = new TypeReference<>() {};

  private final JdbcTemplate jdbc;
  private final ObjectMapper json;

  public JdbcImportaciones(JdbcTemplate jdbc, ObjectMapper json) {
    this.jdbc = jdbc;
    this.json = json;
  }

  @Override
  public void crear(Importacion i) {
    jdbc.update(
        "INSERT INTO importaciones (" + COLUMNAS + ") VALUES (?, ?, ?, ?, ?, ?, ?, ?::jsonb, ?, ?)",
        i.id(),
        i.fuente().name(),
        i.estado().valor(),
        i.registrosLeidos(),
        i.registrosInvalidos(),
        i.ciudadanosNuevos(),
        i.duplicadosFusionados(),
        aJson(i.errores()),
        Sql.marca(i.creadaEn()),
        Sql.marca(i.completadaEn()));
  }

  @Override
  public void actualizar(Importacion i) {
    jdbc.update(
        "UPDATE importaciones SET estado = ?, ciudadanos_nuevos = ?, duplicados_fusionados = ?, "
            + "completada_en = ? WHERE id = ?",
        i.estado().valor(),
        i.ciudadanosNuevos(),
        i.duplicadosFusionados(),
        Sql.marca(i.completadaEn()),
        i.id());
  }

  @Override
  public Optional<Importacion> buscar(UUID id) {
    return jdbc
        .query("SELECT " + COLUMNAS + " FROM importaciones WHERE id = ?", this::fila, id)
        .stream()
        .findFirst();
  }

  @Override
  public List<UUID> pendientes() {
    return jdbc.query(
        "SELECT id FROM importaciones WHERE estado = 'pendiente' ORDER BY creada_en, id",
        (rs, n) -> Sql.uuid(rs, "id"));
  }

  private Importacion fila(ResultSet rs, int numero) throws SQLException {
    return new Importacion(
        Sql.uuid(rs, "id"),
        Fuente.valueOf(rs.getString("fuente")),
        Importacion.Estado.deValor(rs.getString("estado")),
        rs.getInt("registros_leidos"),
        rs.getInt("registros_invalidos"),
        rs.getInt("ciudadanos_nuevos"),
        rs.getInt("duplicados_fusionados"),
        deJson(rs.getString("errores")),
        Sql.instante(rs, "creada_en"),
        Sql.instante(rs, "completada_en"));
  }

  private String aJson(List<ErrorFila> errores) {
    try {
      return json.writeValueAsString(errores);
    } catch (JsonProcessingException e) {
      throw new UncheckedIOException(e);
    }
  }

  private List<ErrorFila> deJson(String texto) {
    try {
      return json.readValue(texto, TIPO_ERRORES);
    } catch (JsonProcessingException e) {
      throw new UncheckedIOException(e);
    }
  }
}
