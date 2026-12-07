package pe.ated.padron.application.puertos;

import java.util.List;
import java.util.Map;
import java.util.UUID;
import pe.ated.padron.domain.DatosProductor;
import pe.ated.padron.domain.PaginaProductores;

/** Dónde se guardan los productores agrarios. */
public interface ProductoresRepositorio {

  /**
   * Guarda los datos de productor de una persona. Si ya tenía, el cultivo y la región se
   * reemplazan por los nuevos; el correo, las hectáreas y el celular solo si los nuevos vienen
   * (un dato que falta no borra el que ya se conocía).
   */
  default void guardar(UUID ciudadanoId, DatosProductor productor) {
    guardarTodos(Map.of(ciudadanoId, productor));
  }

  /** Lo mismo que {@link #guardar} para muchas personas a la vez, en lotes. */
  void guardarTodos(Map<UUID, DatosProductor> productoresPorCiudadano);

  /**
   * Productores con correo, ordenados de forma estable por su identificador.
   *
   * @param cultivoClave cultivo según {@link pe.ated.padron.domain.Claves#cultivo}, o {@code null}
   *     para no filtrar
   * @param regiones regiones según {@link pe.ated.padron.domain.Claves#region}; vacía para no
   *     filtrar
   * @param pagina empieza en 1
   */
  PaginaProductores buscar(String cultivoClave, List<String> regiones, int pagina, int tamano);
}
