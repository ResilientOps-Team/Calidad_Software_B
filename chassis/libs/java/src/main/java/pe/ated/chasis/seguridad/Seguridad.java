package pe.ated.chasis.seguridad;

import jakarta.servlet.http.HttpServletRequest;
import java.util.Arrays;
import java.util.Optional;
import pe.ated.chasis.problema.ProblemaException;

/** Acceso a la identidad de la petición, validada por {@link JwtFiltro}. */
public final class Seguridad {

  /** Atributo de la petición donde {@link JwtFiltro} deja la {@link Identidad}. */
  public static final String ATRIBUTO_IDENTIDAD = Identidad.class.getName() + ".vigente";

  private Seguridad() {}

  /** La identidad de la petición, si el filtro de JWT la validó. */
  public static Optional<Identidad> identidad(HttpServletRequest peticion) {
    return peticion.getAttribute(ATRIBUTO_IDENTIDAD) instanceof Identidad i
        ? Optional.of(i)
        : Optional.empty();
  }

  /**
   * Exige que la petición tenga uno de los roles; si no, lanza 401 (sin identidad) o 403 (rol
   * insuficiente), en formato Problem Details.
   */
  public static Identidad exigirRol(HttpServletRequest peticion, Rol... permitidos) {
    Identidad identidad =
        identidad(peticion)
            .orElseThrow(() -> new ProblemaException(401, "Falta un JWT válido en Authorization."));
    if (Arrays.stream(permitidos).noneMatch(r -> r == identidad.rol())) {
      String roles =
          String.join(" o ", Arrays.stream(permitidos).map(Rol::valor).toArray(String[]::new));
      throw new ProblemaException(403, "Esta operación exige el rol " + roles + ".");
    }
    return identidad;
  }
}
