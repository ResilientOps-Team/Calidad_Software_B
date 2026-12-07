package pe.ated.padron.domain;

import java.time.LocalDate;
import java.util.List;

/**
 * Puerto hacia {@code motor-coincidencias} (G3): dice qué registros se parecen. Lo implementa un
 * cliente HTTP en la capa {@code infra}; el dominio solo conoce esta interfaz.
 */
public interface MotorCoincidencias {

  /**
   * Compara los registros del lote entre sí y devuelve los pares cuyo score llega al umbral.
   *
   * <p>El motor no guarda estado: solo compara lo que viaja en la misma llamada.
   *
   * @throws MotorNoDisponibleException si no responde a tiempo o el circuito está abierto
   */
  List<ParSimilar> agrupar(List<RegistroComparable> registros, double umbral);

  /**
   * Un registro tal como lo entiende el motor.
   *
   * @param id único dentro de la llamada; ASCII, de 1 a 64 caracteres
   */
  record RegistroComparable(
      String id,
      String nombres,
      String apellidoPaterno,
      String apellidoMaterno,
      LocalDate fechaNacimiento) {}

  /** Dos registros que el motor considera parecidos; {@code score} está entre 0 y 1. */
  record ParSimilar(String a, String b, double score) {}
}
