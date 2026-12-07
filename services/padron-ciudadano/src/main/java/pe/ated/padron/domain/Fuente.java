package pe.ated.padron.domain;

import java.util.Locale;
import java.util.Optional;

/** Ministerio simulado del que viene un CSV. El orden de declaración es la prioridad de sus datos. */
public enum Fuente {
  /** Escribe los nombres como se dicen (mayúsculas y minúsculas) y separa los apellidos. */
  MINSA,
  PRODUCE,
  MINAGRI;

  /** Interpreta el valor que llega por HTTP; vacío si no es una fuente conocida. */
  public static Optional<Fuente> desdeTexto(String texto) {
    if (texto == null) {
      return Optional.empty();
    }
    String limpio = texto.strip().toUpperCase(Locale.ROOT);
    for (Fuente fuente : values()) {
      if (fuente.name().equals(limpio)) {
        return Optional.of(fuente);
      }
    }
    return Optional.empty();
  }
}
