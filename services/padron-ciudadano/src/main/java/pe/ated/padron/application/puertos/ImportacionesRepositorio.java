package pe.ated.padron.application.puertos;

import java.util.List;
import java.util.Optional;
import java.util.UUID;
import pe.ated.padron.domain.Importacion;

/** Dónde se guardan las importaciones. */
public interface ImportacionesRepositorio {

  void crear(Importacion importacion);

  /** Actualiza el estado y los contadores de una importación que ya existe. */
  void actualizar(Importacion importacion);

  Optional<Importacion> buscar(UUID id);

  /** Las importaciones que esperan al motor, de la más antigua a la más reciente. */
  List<UUID> pendientes();
}
