package pe.ated.padron.domain;

import java.time.LocalDate;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/** Constructores de datos de prueba. */
final class Ejemplos {

  static final LocalDate NACIMIENTO = LocalDate.of(1985, 3, 14);

  private Ejemplos() {}

  static RegistroFuente registro(
      Fuente fuente, String codigo, String dni, String nombres, String paterno, LocalDate fecha) {
    return new RegistroFuente(
        fuente, codigo, dni, nombres, paterno, null, fecha, null, null, Map.of(), Set.of());
  }

  static RegistroFuente conDni(String codigo, String dni, String nombres, String paterno) {
    return registro(Fuente.MINSA, codigo, dni, nombres, paterno, NACIMIENTO);
  }

  static RegistroFuente sinDni(String codigo, String nombres, String paterno, LocalDate fecha) {
    return registro(Fuente.MINAGRI, codigo, null, nombres, paterno, fecha);
  }

  static Ciudadano ciudadano(String dni, String nombres, String paterno, LocalDate fecha) {
    return new Ciudadano(UUID.randomUUID(), dni, nombres, paterno, null, fecha, null);
  }
}
