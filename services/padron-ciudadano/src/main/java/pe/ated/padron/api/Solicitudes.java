package pe.ated.padron.api;

import java.util.function.Supplier;
import pe.ated.chasis.problema.ProblemaException;
import pe.ated.chasis.seguridad.Rol;
import pe.ated.padron.application.NoEncontradoException;

/** Lo que comparten los controladores: roles, validación de parámetros y el 404. */
final class Solicitudes {

  /** Todos los roles: consultar no exige uno en particular. */
  static final Rol[] CUALQUIER_ROL = Rol.values();

  static final int TAMANO_MAXIMO = 500;
  static final int CULTIVO_MAXIMO = 60;
  static final int REGION_MAXIMA = 200;

  private Solicitudes() {}

  /** Ejecuta la consulta; si no encuentra lo pedido responde 404 en formato Problem Details. */
  static <T> T conNoEncontrado(Supplier<T> consulta) {
    try {
      return consulta.get();
    } catch (NoEncontradoException e) {
      throw new ProblemaException(404, e.getMessage());
    }
  }

  /** 400 si algún parámetro de la lista de productores no cumple el contrato. */
  static void validarListaDeProductores(String cultivo, String region, int pagina, int tamano) {
    exigirPagina(pagina);
    exigirTamano(tamano);
    exigirLongitud("cultivo", cultivo, CULTIVO_MAXIMO);
    exigirLongitud("region", region, REGION_MAXIMA);
  }

  private static void exigirPagina(int pagina) {
    if (pagina < 1) {
      throw new ProblemaException(400, "El parámetro 'pagina' debe ser 1 o más.");
    }
  }

  private static void exigirTamano(int tamano) {
    if (tamano < 1 || tamano > TAMANO_MAXIMO) {
      throw new ProblemaException(
          400, "El parámetro 'tamano' debe estar entre 1 y " + TAMANO_MAXIMO + ".");
    }
  }

  private static void exigirLongitud(String nombre, String valor, int maximo) {
    if (valor != null && valor.length() > maximo) {
      throw new ProblemaException(
          400, "El parámetro '" + nombre + "' admite hasta " + maximo + " caracteres.");
    }
  }
}
