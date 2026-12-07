package pe.ated.padron.infra;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.UncheckedIOException;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Types;
import java.time.Instant;
import java.time.LocalDate;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.UUID;
import org.springframework.jdbc.core.BatchPreparedStatementSetter;
import org.springframework.jdbc.core.JdbcTemplate;
import pe.ated.padron.application.puertos.RegistrosRepositorio;
import pe.ated.padron.domain.DatosProductor;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.RegistroFuente;
import pe.ated.padron.domain.RegistroGuardado;

/** Registros de las fuentes (el linaje) en la tabla {@code registros_fuente}. */
public final class JdbcRegistros implements RegistrosRepositorio {

  /** Filas por lote: un CSV de 10 000 registros se guarda en diez viajes a la base. */
  static final int TAMANO_LOTE = 1_000;

  private static final String COLUMNAS =
      "id, importacion_id, ciudadano_id, fuente, codigo_origen, dni, nombres, apellido_paterno, "
          + "apellido_materno, fecha_nacimiento, ubigeo, cultivo, region, hectareas, celular, "
          + "correo, datos, inconsistencias, fecha_importacion";

  /** El orden de las columnas es el de los parámetros de {@code insertarLote}. */
  private static final String INSERTAR =
      "INSERT INTO registros_fuente (orden, id, importacion_id, fuente, codigo_origen, dni, "
          + "nombres, apellido_paterno, apellido_materno, fecha_nacimiento, ubigeo, cultivo, "
          + "region, hectareas, celular, correo, datos, inconsistencias, fecha_importacion) "
          + "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?::jsonb, ?, ?)";

  private static final TypeReference<Map<String, String>> TIPO_DATOS = new TypeReference<>() {};

  private final JdbcTemplate jdbc;
  private final ObjectMapper json;

  public JdbcRegistros(JdbcTemplate jdbc, ObjectMapper json) {
    this.jdbc = jdbc;
    this.json = json;
  }

  @Override
  public void insertar(UUID importacionId, Instant fechaImportacion, List<RegistroFuente> registros) {
    for (int desde = 0; desde < registros.size(); desde += TAMANO_LOTE) {
      List<RegistroFuente> lote =
          registros.subList(desde, Math.min(desde + TAMANO_LOTE, registros.size()));
      insertarLote(importacionId, fechaImportacion, desde, lote);
    }
  }

  private void insertarLote(
      UUID importacionId, Instant fechaImportacion, int primerOrden, List<RegistroFuente> lote) {
    jdbc.batchUpdate(
        INSERTAR,
        new BatchPreparedStatementSetter() {
          @Override
          public void setValues(PreparedStatement ps, int i) throws SQLException {
            RegistroFuente r = lote.get(i);
            DatosProductor p = r.productor();
            int c = 1;
            ps.setInt(c++, primerOrden + i);
            ps.setObject(c++, UUID.randomUUID());
            ps.setObject(c++, importacionId);
            ps.setString(c++, r.fuente().name());
            ps.setString(c++, r.codigoOrigen());
            ps.setString(c++, r.dni());
            ps.setString(c++, r.nombres());
            ps.setString(c++, r.apellidoPaterno());
            ps.setString(c++, r.apellidoMaterno());
            ps.setObject(c++, r.fechaNacimiento(), Types.DATE);
            ps.setString(c++, r.ubigeo());
            ps.setString(c++, p == null ? null : p.cultivo());
            ps.setString(c++, p == null ? null : p.departamento());
            ps.setBigDecimal(c++, p == null ? null : p.hectareas());
            ps.setString(c++, p == null ? null : p.celular());
            ps.setString(c++, p == null ? null : p.correo());
            ps.setString(c++, aJson(r.datos()));
            ps.setArray(
                c++,
                ps.getConnection()
                    .createArrayOf("text", new TreeSet<>(r.inconsistencias()).toArray()));
            ps.setObject(c, Sql.marca(fechaImportacion));
          }

          @Override
          public int getBatchSize() {
            return lote.size();
          }
        });
  }

  @Override
  public List<RegistroGuardado> pendientes(UUID importacionId) {
    return jdbc.query(
        "SELECT " + COLUMNAS + " FROM registros_fuente "
            + "WHERE importacion_id = ? AND ciudadano_id IS NULL ORDER BY orden",
        this::fila,
        importacionId);
  }

  @Override
  public void asociar(Map<UUID, UUID> ciudadanoPorRegistro) {
    List<Map.Entry<UUID, UUID>> pares = List.copyOf(ciudadanoPorRegistro.entrySet());
    // Un solo UPDATE por lote, no uno por fila: el driver no agrupa los UPDATE y cada uno costaba un
    // viaje a la base.
    for (int desde = 0; desde < pares.size(); desde += TAMANO_LOTE) {
      List<Map.Entry<UUID, UUID>> lote =
          pares.subList(desde, Math.min(desde + TAMANO_LOTE, pares.size()));
      UUID[] registros = lote.stream().map(Map.Entry::getKey).toArray(UUID[]::new);
      UUID[] ciudadanos = lote.stream().map(Map.Entry::getValue).toArray(UUID[]::new);
      jdbc.update(
          con -> {
            PreparedStatement ps =
                con.prepareStatement(
                    "UPDATE registros_fuente r SET ciudadano_id = m.ciudadano_id "
                        + "FROM unnest(?::uuid[], ?::uuid[]) AS m(id, ciudadano_id) "
                        + "WHERE r.id = m.id");
            ps.setArray(1, con.createArrayOf("uuid", registros));
            ps.setArray(2, con.createArrayOf("uuid", ciudadanos));
            return ps;
          });
    }
  }

  @Override
  public List<RegistroGuardado> deCiudadano(UUID ciudadanoId) {
    return jdbc.query(
        "SELECT " + COLUMNAS + " FROM registros_fuente WHERE ciudadano_id = ? "
            + "ORDER BY fecha_importacion, orden, id",
        this::fila,
        ciudadanoId);
  }

  private RegistroGuardado fila(ResultSet rs, int numero) throws SQLException {
    String cultivo = rs.getString("cultivo");
    String region = rs.getString("region");
    DatosProductor productor =
        cultivo == null || region == null
            ? null
            : new DatosProductor(
                cultivo,
                region,
                rs.getBigDecimal("hectareas"),
                rs.getString("celular"),
                rs.getString("correo"));
    RegistroFuente registro =
        new RegistroFuente(
            Fuente.valueOf(rs.getString("fuente")),
            rs.getString("codigo_origen"),
            rs.getString("dni"),
            rs.getString("nombres"),
            rs.getString("apellido_paterno"),
            rs.getString("apellido_materno"),
            rs.getObject("fecha_nacimiento", LocalDate.class),
            rs.getString("ubigeo"),
            productor,
            deJson(rs.getString("datos")),
            Set.copyOf(Arrays.asList((String[]) rs.getArray("inconsistencias").getArray())));
    return new RegistroGuardado(
        Sql.uuid(rs, "id"),
        Sql.uuid(rs, "importacion_id"),
        Sql.uuid(rs, "ciudadano_id"),
        Sql.instante(rs, "fecha_importacion"),
        registro);
  }

  private String aJson(Map<String, String> datos) {
    try {
      return json.writeValueAsString(datos);
    } catch (JsonProcessingException e) {
      throw new UncheckedIOException(e);
    }
  }

  private Map<String, String> deJson(String texto) {
    try {
      return json.readValue(texto, TIPO_DATOS);
    } catch (JsonProcessingException e) {
      throw new UncheckedIOException(e);
    }
  }
}
