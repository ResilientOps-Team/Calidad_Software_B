package pe.ated.chasis.salud;

/**
 * Una dependencia que {@code GET /ready} debe comprobar (base de datos, broker, etc.). Cada servicio
 * registra las suyas como beans de Spring.
 */
public interface ComprobacionSalud {

  /** Nombre corto de la dependencia, por ejemplo {@code base-de-datos}. */
  String nombre();

  /** {@code true} si la dependencia responde. Si lanza una excepción cuenta como caída. */
  boolean responde();
}
