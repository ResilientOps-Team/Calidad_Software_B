package pe.ated.padron.application;

import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import pe.ated.padron.application.puertos.ImportacionesRepositorio;
import pe.ated.padron.domain.MotorNoDisponibleException;

/**
 * Consolida las importaciones que quedaron {@code pendiente} porque el motor de coincidencias no
 * respondía. Se ejecuta cada cierto tiempo; si el motor sigue caído, para en la primera y vuelve a
 * intentar en la siguiente ronda.
 */
public final class ReintentarPendientes {

  private static final Logger LOG = LoggerFactory.getLogger(ReintentarPendientes.class);

  private final ImportacionesRepositorio importaciones;
  private final ConsolidarImportacion consolidar;

  public ReintentarPendientes(
      ImportacionesRepositorio importaciones, ConsolidarImportacion consolidar) {
    this.importaciones = importaciones;
    this.consolidar = consolidar;
  }

  /** @return cuántas importaciones se consolidaron en esta ronda */
  public int ejecutar() {
    int consolidadas = 0;
    for (UUID id : importaciones.pendientes()) {
      try {
        consolidar.ejecutar(id);
        consolidadas++;
      } catch (MotorNoDisponibleException e) {
        LOG.info("el motor de coincidencias sigue sin responder; se reintenta más tarde");
        break;
      } catch (RuntimeException e) {
        // Una importación que falla no debe impedir que se consoliden las demás.
        LOG.error("no se pudo consolidar la importación {}: {}", id, e.getClass().getName());
      }
    }
    return consolidadas;
  }
}
