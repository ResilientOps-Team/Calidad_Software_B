package pe.ated.chasis.seguridad;

/**
 * Quién hace la petición, según un JWT válido.
 *
 * @param usuario claim {@code sub}
 * @param rol claim {@code rol}
 */
public record Identidad(String usuario, Rol rol) {}
