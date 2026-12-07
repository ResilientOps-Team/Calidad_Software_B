package pe.ated.padron.application.fuentes;

import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import java.util.regex.Pattern;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVParser;
import org.apache.commons.csv.CSVRecord;

/**
 * Catálogo de distritos del INEI (data/ubigeo). Valida códigos y traduce los nombres de
 * departamento, provincia y distrito que escribe MINAGRI al código de seis dígitos.
 */
public final class CatalogoUbigeo {

  private static final String RECURSO = "/catalogos/ubigeo_distritos.csv";
  private static final Pattern SEIS_DIGITOS = Pattern.compile("[0-9]{6}");

  private final Map<String, String> departamentoPorCodigo = new HashMap<>();
  private final Map<String, String> codigoPorNombres = new HashMap<>();

  /** Lee el catálogo que se empaqueta con el servicio. */
  public static CatalogoUbigeo cargar() {
    try (InputStream in = CatalogoUbigeo.class.getResourceAsStream(RECURSO)) {
      if (in == null) {
        throw new IllegalStateException("no se encontró el catálogo de ubigeos " + RECURSO);
      }
      return new CatalogoUbigeo(new InputStreamReader(in, StandardCharsets.UTF_8));
    } catch (IOException e) {
      throw new UncheckedIOException(e);
    }
  }

  /** Columnas: {@code ubigeo, departamento, provincia, distrito, ...}. */
  public CatalogoUbigeo(Reader csv) throws IOException {
    try (CSVParser parser =
        CSVFormat.DEFAULT.builder().setHeader().setSkipHeaderRecord(true).build().parse(csv)) {
      for (CSVRecord fila : parser) {
        String codigo = fila.get("ubigeo").strip();
        if (!SEIS_DIGITOS.matcher(codigo).matches()) {
          throw new IllegalStateException(
              "ubigeo inválido en el catálogo, fila " + fila.getRecordNumber());
        }
        String departamento = fila.get("departamento");
        departamentoPorCodigo.put(codigo, departamento);
        codigoPorNombres.put(
            clave(departamento, fila.get("provincia"), fila.get("distrito")), codigo);
      }
    }
  }

  public int tamano() {
    return departamentoPorCodigo.size();
  }

  public boolean existe(String codigo) {
    return codigo != null && departamentoPorCodigo.containsKey(codigo);
  }

  /** El código del distrito que se llama así, sin importar tildes ni mayúsculas. */
  public Optional<String> codigo(String departamento, String provincia, String distrito) {
    return Optional.ofNullable(codigoPorNombres.get(clave(departamento, provincia, distrito)));
  }

  /** El nombre del departamento al que pertenece el ubigeo. */
  public Optional<String> departamento(String codigo) {
    return Optional.ofNullable(departamentoPorCodigo.get(codigo));
  }

  private static String clave(String departamento, String provincia, String distrito) {
    return TextoCsv.claveDeLugar(departamento)
        + "|"
        + TextoCsv.claveDeLugar(provincia)
        + "|"
        + TextoCsv.claveDeLugar(distrito);
  }
}
