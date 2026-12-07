package pe.ated.padron.infra;

import java.util.function.Supplier;
import org.springframework.dao.ConcurrencyFailureException;
import org.springframework.transaction.support.TransactionTemplate;
import pe.ated.padron.application.puertos.UnidadDeTrabajo;

/**
 * Una transacción por unidad de trabajo. CockroachDB resuelve los choques entre transacciones
 * abortando una con SQLSTATE 40001; esa transacción hay que repetirla entera, así que se reintenta
 * unas pocas veces antes de rendirse.
 */
public final class JdbcUnidadDeTrabajo implements UnidadDeTrabajo {

  /** Cuántas veces se intenta una unidad de trabajo antes de dar el error. */
  static final int INTENTOS = 3;

  private final TransactionTemplate transaccion;

  public JdbcUnidadDeTrabajo(TransactionTemplate transaccion) {
    this.transaccion = transaccion;
  }

  @Override
  public <T> T ejecutar(Supplier<T> trabajo) {
    for (int intento = 1; ; intento++) {
      try {
        return transaccion.execute(estado -> trabajo.get());
      } catch (ConcurrencyFailureException e) {
        if (intento == INTENTOS) {
          throw e;
        }
      }
    }
  }
}
