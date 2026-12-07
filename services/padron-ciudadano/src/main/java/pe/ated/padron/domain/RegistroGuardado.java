package pe.ated.padron.domain;

import java.time.Instant;
import java.util.UUID;

/**
 * Un registro de fuente ya guardado: el linaje de una persona.
 *
 * @param ciudadanoId la persona a la que se asoció; {@code null} si la importación está pendiente
 */
public record RegistroGuardado(
    UUID id,
    UUID importacionId,
    UUID ciudadanoId,
    Instant fechaImportacion,
    RegistroFuente registro) {}
