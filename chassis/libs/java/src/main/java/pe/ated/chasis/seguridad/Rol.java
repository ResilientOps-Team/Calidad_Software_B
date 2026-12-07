package pe.ated.chasis.seguridad;

import java.util.Arrays;
import java.util.Optional;

/** Roles del sistema (estándar de seguridad del chasis). */
public enum Rol {
  OPERADOR("operador"),
  FUNCIONARIO("funcionario"),
  AUTORIDAD("autoridad");

  private final String valor;

  Rol(String valor) {
    this.valor = valor;
  }

  /** Nombre del rol tal como va en el claim {@code rol} del JWT. */
  public String valor() {
    return valor;
  }

  /** Rol con ese nombre, o vacío si no existe. */
  public static Optional<Rol> deValor(String valor) {
    return Arrays.stream(values()).filter(r -> r.valor.equals(valor)).findFirst();
  }
}
