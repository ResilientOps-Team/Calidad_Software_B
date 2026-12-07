package pe.ated.padron.application.puertos;

import java.util.function.Supplier;

/** Ejecuta varias escrituras de forma atómica: o se guardan todas o ninguna. */
public interface UnidadDeTrabajo {

  <T> T ejecutar(Supplier<T> trabajo);
}
