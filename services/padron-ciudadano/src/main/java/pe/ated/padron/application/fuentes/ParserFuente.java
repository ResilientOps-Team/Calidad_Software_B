package pe.ated.padron.application.fuentes;

import java.io.IOException;
import java.io.StringReader;
import java.io.UncheckedIOException;
import java.time.Clock;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.time.format.ResolverStyle;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVParser;
import org.apache.commons.csv.CSVRecord;
import pe.ated.padron.application.fuentes.ResultadoParseo.FilaRechazada;
import pe.ated.padron.domain.Dni;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Inconsistencia;
import pe.ated.padron.domain.RegistroFuente;
import pe.ated.padron.domain.SeparadorApellidos;
import pe.ated.padron.domain.SeparadorApellidos.Apellidos;

/**
 * Lee el CSV de una fuente. Cada ministerio tiene su formato (separador, columnas, fechas,
 * apellidos juntos o separados): una subclase por fuente decide cómo convertir una fila, y esta
 * clase pone lo común: cabecera, filas inválidas, limpieza de DNI, fechas y ubigeo.
 */
abstract class ParserFuente {

  /** El motor rechaza nombres de más de 100 caracteres. */
  private static final int LARGO_MAXIMO_NOMBRE = 100;

  private static final LocalDate PRIMER_NACIMIENTO = LocalDate.of(1900, 1, 1);

  private final Fuente fuente;
  private final char separador;
  private final Set<String> columnasObligatorias;
  private final CatalogoUbigeo ubigeos;
  private final Clock reloj;

  ParserFuente(
      Fuente fuente,
      char separador,
      Set<String> columnasObligatorias,
      CatalogoUbigeo ubigeos,
      Clock reloj) {
    this.fuente = fuente;
    this.separador = separador;
    this.columnasObligatorias = columnasObligatorias;
    this.ubigeos = ubigeos;
    this.reloj = reloj;
  }

  final Fuente fuente() {
    return fuente;
  }

  /** {@code true} si la primera línea del texto es una cabecera con las columnas de esta fuente. */
  final boolean reconoce(String texto) {
    try (CSVParser parser = abrir(texto)) {
      Iterator<CSVRecord> filas = parser.iterator();
      return filas.hasNext()
          && indiceDeColumnas(filas.next()).keySet().containsAll(columnasObligatorias);
    } catch (IOException | UncheckedIOException | IllegalArgumentException e) {
      return false;
    }
  }

  /**
   * Lee todas las filas. Una fila inválida se anota y se sigue con la siguiente.
   *
   * @throws CsvInvalidoException si el archivo está vacío, mal formado o le faltan columnas
   */
  final ResultadoParseo parsear(String texto) {
    List<RegistroFuente> registros = new ArrayList<>();
    List<FilaRechazada> rechazadas = new ArrayList<>();
    try (CSVParser parser = abrir(texto)) {
      Iterator<CSVRecord> filas = parser.iterator();
      if (!filas.hasNext()) {
        throw new CsvInvalidoException("el archivo está vacío");
      }
      CSVRecord filaCabecera = filas.next();
      Map<String, Integer> indice;
      try {
        indice = indiceDeColumnas(filaCabecera);
      } catch (IllegalArgumentException e) {
        throw new CsvInvalidoException("el archivo tiene columnas repetidas");
      }
      verificarColumnas(indice);
      List<String> cabecera = filaCabecera.toList();
      while (filas.hasNext()) {
        CSVRecord registro = filas.next();
        int numero = (int) registro.getRecordNumber();
        if (registro.size() != indice.size()) {
          rechazadas.add(
              new FilaRechazada(
                  numero,
                  "la fila tiene " + registro.size() + " columnas y se esperaban " + indice.size()));
          continue;
        }
        try {
          registros.add(convertir(new Fila(registro, indice, cabecera)));
        } catch (FilaInvalidaException e) {
          rechazadas.add(new FilaRechazada(numero, e.getMessage()));
        }
      }
    } catch (UncheckedIOException | IOException e) {
      throw new CsvInvalidoException("el archivo no es un CSV bien formado", e);
    }
    return new ResultadoParseo(fuente, registros, rechazadas);
  }

  /** Convierte una fila; {@link FilaInvalidaException} si no se puede importar. */
  abstract RegistroFuente convertir(Fila fila) throws FilaInvalidaException;

  // ---- Lectura del CSV ----

  private CSVParser abrir(String texto) throws IOException {
    CSVFormat formato =
        CSVFormat.DEFAULT.builder().setDelimiter(separador).setIgnoreEmptyLines(true).build();
    return formato.parse(new StringReader(texto));
  }

  /** Nombre de columna normalizado → posición. Dos columnas con el mismo nombre no se admiten. */
  private static Map<String, Integer> indiceDeColumnas(CSVRecord cabecera) {
    Map<String, Integer> indice = new LinkedHashMap<>();
    for (int i = 0; i < cabecera.size(); i++) {
      String nombre = TextoCsv.claveDeColumna(cabecera.get(i));
      if (indice.putIfAbsent(nombre, i) != null) {
        throw new IllegalArgumentException("columna repetida");
      }
    }
    return indice;
  }

  private void verificarColumnas(Map<String, Integer> indice) {
    List<String> faltan =
        columnasObligatorias.stream().filter(c -> !indice.containsKey(c)).sorted().toList();
    if (!faltan.isEmpty()) {
      throw new CsvInvalidoException(
          "el archivo no tiene las columnas de " + fuente + ": faltan " + String.join(", ", faltan));
    }
  }

  // ---- Limpieza común ----

  /** DNI de la fila: {@code null} si no trae; anota la inconsistencia correspondiente. */
  final String dni(String crudo, Set<String> inconsistencias) throws FilaInvalidaException {
    try {
      Optional<Dni.Normalizado> dni = Dni.normalizar(crudo);
      if (dni.isEmpty()) {
        inconsistencias.add(Inconsistencia.DNI_FALTANTE);
        return null;
      }
      if (dni.get().rellenado()) {
        inconsistencias.add(Inconsistencia.DNI_SIN_CEROS);
      }
      return dni.get().valor();
    } catch (IllegalArgumentException e) {
      throw new FilaInvalidaException(e.getMessage());
    }
  }

  /** Fecha de nacimiento: {@code null} si no trae; inválida si no existe o no es creíble. */
  final LocalDate fecha(String crudo, DateTimeFormatter formato, Set<String> inconsistencias)
      throws FilaInvalidaException {
    String texto = TextoCsv.limpiar(crudo);
    if (texto == null) {
      inconsistencias.add(Inconsistencia.FECHA_FALTANTE);
      return null;
    }
    LocalDate fecha;
    try {
      fecha = LocalDate.parse(texto, formato.withResolverStyle(ResolverStyle.STRICT));
    } catch (DateTimeException e) {
      throw new FilaInvalidaException("la fecha de nacimiento no es válida");
    }
    if (fecha.isBefore(PRIMER_NACIMIENTO) || fecha.isAfter(LocalDate.now(reloj))) {
      throw new FilaInvalidaException("la fecha de nacimiento no es creíble");
    }
    return fecha;
  }

  /** Un nombre o apellido limpio, de a lo sumo 100 caracteres. */
  final String nombre(
      String crudo, String campo, boolean obligatorio, Set<String> inconsistencias)
      throws FilaInvalidaException {
    String limpio = TextoCsv.limpiar(crudo);
    if (limpio == null) {
      if (obligatorio) {
        throw new FilaInvalidaException("falta el campo " + campo);
      }
      return null;
    }
    if (limpio.length() > LARGO_MAXIMO_NOMBRE) {
      throw new FilaInvalidaException(
          "el campo " + campo + " tiene más de " + LARGO_MAXIMO_NOMBRE + " caracteres");
    }
    if (TextoCsv.tieneEspaciosExtra(crudo)) {
      inconsistencias.add(Inconsistencia.ESPACIOS_EXTRA);
    }
    return limpio;
  }

  /**
   * Paterno y materno de una fuente que los guarda en columnas separadas. Si el materno viene
   * vacío y el paterno trae dos apellidos, los separa ("apellidos juntos").
   */
  final Apellidos apellidos(String paternoCrudo, String maternoCrudo, Set<String> inconsistencias)
      throws FilaInvalidaException {
    String paterno = nombre(paternoCrudo, "apellido paterno", true, inconsistencias);
    String materno = nombre(maternoCrudo, "apellido materno", false, inconsistencias);
    if (materno == null && SeparadorApellidos.contar(paterno) >= 2) {
      inconsistencias.add(Inconsistencia.APELLIDOS_JUNTOS);
      return SeparadorApellidos.separar(paterno);
    }
    if (materno == null) {
      inconsistencias.add(Inconsistencia.APELLIDO_MATERNO_FALTANTE);
    }
    return new Apellidos(paterno, materno);
  }

  /** Paterno y materno de una fuente que los guarda en una sola columna. */
  final Apellidos apellidosJuntos(String crudo, Set<String> inconsistencias)
      throws FilaInvalidaException {
    Apellidos apellidos =
        SeparadorApellidos.separar(nombre(crudo, "apellidos", true, inconsistencias));
    if (apellidos.materno() == null) {
      inconsistencias.add(Inconsistencia.APELLIDO_MATERNO_FALTANTE);
    }
    return apellidos;
  }

  /** Ubigeo dado como código (con o sin el 0 inicial perdido); {@code null} si no es del INEI. */
  final String ubigeo(String crudo, Set<String> inconsistencias) {
    String texto = TextoCsv.limpiar(crudo);
    if (texto == null) {
      inconsistencias.add(Inconsistencia.UBIGEO_FALTANTE);
      return null;
    }
    boolean sinCeros = texto.length() < 6 && texto.chars().allMatch(c -> c >= '0' && c <= '9');
    String codigo = sinCeros ? "0".repeat(6 - texto.length()) + texto : texto;
    if (!ubigeos.existe(codigo)) {
      inconsistencias.add(Inconsistencia.UBIGEO_DESCONOCIDO);
      return null;
    }
    return codigo;
  }

  /** Ubigeo dado por los nombres de departamento, provincia y distrito. */
  final String ubigeo(
      String departamento, String provincia, String distrito, Set<String> inconsistencias) {
    if (TextoCsv.limpiar(departamento) == null
        && TextoCsv.limpiar(provincia) == null
        && TextoCsv.limpiar(distrito) == null) {
      inconsistencias.add(Inconsistencia.UBIGEO_FALTANTE);
      return null;
    }
    Optional<String> codigo = ubigeos.codigo(departamento, provincia, distrito);
    if (codigo.isEmpty()) {
      inconsistencias.add(Inconsistencia.UBIGEO_DESCONOCIDO);
    }
    return codigo.orElse(null);
  }

  final CatalogoUbigeo catalogo() {
    return ubigeos;
  }

  static Set<String> nuevasInconsistencias() {
    return new LinkedHashSet<>();
  }

  /** Una fila del CSV, con acceso por nombre de columna. */
  static final class Fila {
    private final CSVRecord registro;
    private final Map<String, Integer> indice;
    private final List<String> cabecera;

    /** {@code cabecera} son los nombres de columna tal como vinieron en el archivo. */
    Fila(CSVRecord registro, Map<String, Integer> indice, List<String> cabecera) {
      this.registro = registro;
      this.indice = indice;
      this.cabecera = cabecera;
    }

    /** El valor tal como vino, o {@code null} si la columna no existe. */
    String crudo(String columna) {
      Integer posicion = indice.get(columna);
      return posicion == null ? null : registro.get(posicion);
    }

    /** La fila entera (columna → valor) tal como vino, para guardar el linaje. */
    Map<String, String> datos() {
      Map<String, String> datos = new LinkedHashMap<>();
      for (int i = 0; i < cabecera.size(); i++) {
        String valor = registro.get(i);
        if (!valor.isEmpty()) {
          datos.put(cabecera.get(i).strip(), valor);
        }
      }
      return datos;
    }
  }

  /** La fila no se puede importar. El mensaje no incluye datos personales. */
  static final class FilaInvalidaException extends Exception {
    private static final long serialVersionUID = 1L;

    FilaInvalidaException(String mensaje) {
      super(mensaje);
    }
  }
}
