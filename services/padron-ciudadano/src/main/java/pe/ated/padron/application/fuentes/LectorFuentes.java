package pe.ated.padron.application.fuentes;

import java.time.Clock;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import pe.ated.padron.domain.Fuente;

/**
 * Punto de entrada para leer el CSV de cualquier fuente: decodifica el archivo, elige el formato
 * (el que indica el usuario o, si no indica, el que corresponde a las columnas de la primera
 * línea) y devuelve las filas ya limpias.
 */
public final class LectorFuentes {

  private final Map<Fuente, ParserFuente> parsers = new EnumMap<>(Fuente.class);

  public LectorFuentes(CatalogoUbigeo ubigeos, Clock reloj) {
    parsers.put(Fuente.MINSA, new ParserMinsa(ubigeos, reloj));
    parsers.put(Fuente.MINAGRI, new ParserMinagri(ubigeos, reloj));
    parsers.put(Fuente.PRODUCE, new ParserProduce(ubigeos, reloj));
  }

  /**
   * Lee un archivo CSV.
   *
   * @param declarada la fuente que indicó el usuario; vacío para detectarla por las columnas
   * @throws CsvInvalidoException si el archivo está vacío, mal formado, no es de ninguna fuente
   *     conocida o no tiene las columnas de la fuente indicada
   */
  public ResultadoParseo leer(byte[] contenido, Optional<Fuente> declarada) {
    String texto = TextoCsv.decodificar(contenido);
    if (texto.isBlank()) {
      throw new CsvInvalidoException("el archivo está vacío");
    }
    Fuente fuente = declarada.orElseGet(() -> detectar(texto));
    return parsers.get(fuente).parsear(texto);
  }

  /** La fuente cuyo formato reconoce la primera línea del texto. */
  Fuente detectar(String texto) {
    List<Fuente> candidatas =
        parsers.values().stream().filter(p -> p.reconoce(texto)).map(ParserFuente::fuente).toList();
    if (candidatas.size() != 1) {
      throw new CsvInvalidoException(
          "no se reconoce la fuente por las columnas del archivo; indícala con el campo fuente");
    }
    return candidatas.get(0);
  }
}
