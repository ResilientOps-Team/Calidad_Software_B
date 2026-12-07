package pe.ated.padron.application.fuentes;

import java.util.List;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.RegistroFuente;

/**
 * Lo que salió de leer un CSV.
 *
 * @param fuente la fuente con cuyo formato se leyó
 * @param registros las filas válidas, en el orden del archivo
 * @param rechazadas las filas inválidas; no detienen la lectura
 */
public record ResultadoParseo(
    Fuente fuente, List<RegistroFuente> registros, List<FilaRechazada> rechazadas) {

  public ResultadoParseo {
    registros = List.copyOf(registros);
    rechazadas = List.copyOf(rechazadas);
  }

  /** Filas de datos del archivo (sin la cabecera). */
  public int filasLeidas() {
    return registros.size() + rechazadas.size();
  }

  /**
   * Una fila inválida.
   *
   * @param fila número de registro del CSV; la cabecera es el 1 y la primera fila de datos el 2
   * @param detalle qué tiene mal; nunca incluye datos personales
   */
  public record FilaRechazada(int fila, String detalle) {}
}
