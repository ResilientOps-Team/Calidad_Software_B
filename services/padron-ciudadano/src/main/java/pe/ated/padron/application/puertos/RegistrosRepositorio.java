package pe.ated.padron.application.puertos;

import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import pe.ated.padron.domain.RegistroFuente;
import pe.ated.padron.domain.RegistroGuardado;

/** Dónde se guardan los registros de las fuentes (el linaje). */
public interface RegistrosRepositorio {

  /** Guarda los registros de una importación, sin asociarlos todavía a ninguna persona. */
  void insertar(UUID importacionId, Instant fechaImportacion, List<RegistroFuente> registros);

  /** Los registros de la importación que aún no tienen persona, en el orden en que se leyeron. */
  List<RegistroGuardado> pendientes(UUID importacionId);

  /** Asocia cada registro (clave) a su persona (valor). */
  void asociar(Map<UUID, UUID> ciudadanoPorRegistro);

  /** El linaje de una persona: sus registros, del más antiguo al más reciente. */
  List<RegistroGuardado> deCiudadano(UUID ciudadanoId);
}
