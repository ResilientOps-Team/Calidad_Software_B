package pe.ated.padron.infra;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import org.junit.jupiter.api.Test;
import org.springframework.dao.CannotAcquireLockException;
import org.springframework.dao.ConcurrencyFailureException;
import org.springframework.transaction.support.TransactionCallback;
import org.springframework.transaction.support.TransactionTemplate;

/** El reintento de las transacciones que CockroachDB aborta (SQLSTATE 40001), sin base de datos. */
class JdbcUnidadDeTrabajoTest {

  private final TransactionTemplate transaccion = mock(TransactionTemplate.class);
  private final JdbcUnidadDeTrabajo unidad = new JdbcUnidadDeTrabajo(transaccion);

  @Test
  @SuppressWarnings("unchecked")
  void devuelveElResultadoDelTrabajo() {
    when(transaccion.execute(any(TransactionCallback.class))).thenReturn("listo");

    assertThat(unidad.ejecutar(() -> "listo")).isEqualTo("listo");
    verify(transaccion, times(1)).execute(any(TransactionCallback.class));
  }

  @Test
  @SuppressWarnings("unchecked")
  void repiteLaTransaccionSiLaBaseLaAborta() {
    when(transaccion.execute(any(TransactionCallback.class)))
        .thenThrow(new CannotAcquireLockException("restart transaction"))
        .thenThrow(new ConcurrencyFailureException("restart transaction"))
        .thenReturn("listo");

    assertThat(unidad.ejecutar(() -> "listo")).isEqualTo("listo");
    verify(transaccion, times(3)).execute(any(TransactionCallback.class));
  }

  @Test
  @SuppressWarnings("unchecked")
  void sePorrendeDespuesDeLosIntentosPermitidos() {
    ConcurrencyFailureException aborto = new ConcurrencyFailureException("restart transaction");
    when(transaccion.execute(any(TransactionCallback.class))).thenThrow(aborto);

    assertThatThrownBy(() -> unidad.ejecutar(() -> "listo")).isSameAs(aborto);
    verify(transaccion, times(JdbcUnidadDeTrabajo.INTENTOS)).execute(any(TransactionCallback.class));
  }

  @Test
  @SuppressWarnings("unchecked")
  void otrosErroresNoSeReintentan() {
    IllegalStateException error = new IllegalStateException("fallo de negocio");
    when(transaccion.execute(any(TransactionCallback.class))).thenThrow(error);

    assertThatThrownBy(() -> unidad.ejecutar(() -> "listo")).isSameAs(error);
    verify(transaccion, times(1)).execute(any(TransactionCallback.class));
  }
}
