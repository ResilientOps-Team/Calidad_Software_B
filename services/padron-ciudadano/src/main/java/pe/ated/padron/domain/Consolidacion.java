package pe.ated.padron.domain;

import java.util.List;
import java.util.UUID;

/**
 * Cómo se reparte un lote de registros entre personas.
 *
 * @param grupos cada grupo es una persona; ordenados por su primer registro en el lote
 * @param fusionesRechazadas pares que el motor consideró iguales pero que las reglas prohíben
 *     (dos DNI distintos, o dos personas que ya existían)
 * @param llamadasAlMotor cuántas veces se consultó al motor
 */
public record Consolidacion(List<Grupo> grupos, int fusionesRechazadas, int llamadasAlMotor) {

  public Consolidacion {
    grupos = List.copyOf(grupos);
  }

  /**
   * Una persona y los registros nuevos que le corresponden.
   *
   * @param ciudadanoExistente la persona que ya estaba en el padrón, o {@code null} si hay que
   *     crearla
   * @param registros al menos uno, en el orden del lote
   */
  public record Grupo(UUID ciudadanoExistente, List<RegistroFuente> registros) {

    public Grupo {
      registros = List.copyOf(registros);
    }

    public boolean esNuevo() {
      return ciudadanoExistente == null;
    }
  }
}
