package pe.ated.padron.application.puertos;

/** Puerto para el SLI de duración de importación (PAD-23). */
@FunctionalInterface
public interface MetricasImportacion {

  /**
   * @param nanosegundos duración de {@code ImportarFuente#ejecutar}
   * @param resultado {@code completada}, {@code pendiente} u {@code error}
   */
  void registrar(long nanosegundos, String resultado);
}
