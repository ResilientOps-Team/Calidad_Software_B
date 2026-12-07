package pe.ated.padron.application.puertos;

import java.util.UUID;
import pe.ated.padron.domain.DatosProductor;
import pe.ated.padron.domain.PaginaProductores;

/** Dónde se guardan los productores agrarios. */
public interface ProductoresRepositorio {

  /** Guarda o reemplaza los datos de productor de una persona. */
  void guardar(UUID ciudadanoId, DatosProductor productor);

  /**
   * Productores con correo, filtrados por cultivo y región (ambos opcionales; sin tildes ni
   * mayúsculas en la región), ordenados de forma estable.
   *
   * @param pagina empieza en 1
   */
  PaginaProductores buscar(String cultivo, String region, int pagina, int tamano);
}
