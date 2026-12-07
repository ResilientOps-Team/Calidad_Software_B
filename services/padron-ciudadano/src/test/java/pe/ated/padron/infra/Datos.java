package pe.ated.padron.infra;

import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import pe.ated.padron.domain.Ciudadano;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Importacion;
import pe.ated.padron.domain.RegistroFuente;

/** Datos de prueba de la capa de persistencia. */
final class Datos {

  /** Con precisión de microsegundos, que es la de la base: así los instantes se comparan con equals. */
  static final Instant AHORA = Instant.parse("2026-12-06T10:15:30.123456Z");

  static final LocalDate NACIMIENTO = LocalDate.of(1985, 3, 14);

  private Datos() {}

  static Ciudadano ciudadano(String dni, String nombres, String paterno, LocalDate fecha) {
    return new Ciudadano(UUID.randomUUID(), dni, nombres, paterno, "RAMOS", fecha, "150101");
  }

  static Importacion importacion(Fuente fuente, Instant creadaEn) {
    return Importacion.nueva(UUID.randomUUID(), fuente, 0, 0, List.of(), creadaEn);
  }

  static RegistroFuente registro(String codigo, String dni, String nombres, String paterno) {
    return new RegistroFuente(
        Fuente.MINSA,
        codigo,
        dni,
        nombres,
        paterno,
        null,
        NACIMIENTO,
        null,
        null,
        Map.of(),
        Set.of());
  }
}
