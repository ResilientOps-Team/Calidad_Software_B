package pe.ated.padron.application;

import pe.ated.padron.application.puertos.ProductoresRepositorio;
import pe.ated.padron.domain.Claves;
import pe.ated.padron.domain.PaginaProductores;

/** Los productores con correo de un cultivo y una o varias regiones: lo que consume notificaciones. */
public final class ListarProductores {

  private final ProductoresRepositorio productores;

  public ListarProductores(ProductoresRepositorio productores) {
    this.productores = productores;
  }

  /**
   * @param cultivo sin distinguir mayúsculas ni tildes; {@code null} o vacío para todos
   * @param regiones una región o varias separadas por comas, sin distinguir mayúsculas ni tildes;
   *     {@code null} o vacío para todas
   * @param pagina desde 1
   */
  public PaginaProductores ejecutar(String cultivo, String regiones, int pagina, int tamano) {
    String clave = Claves.cultivo(cultivo);
    return productores.buscar(
        clave.isEmpty() ? null : clave, Claves.regiones(regiones), pagina, tamano);
  }
}
