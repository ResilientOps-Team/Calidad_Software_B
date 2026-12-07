package pe.ated.padron.application;

import java.util.UUID;
import pe.ated.padron.application.puertos.ImportacionesRepositorio;
import pe.ated.padron.domain.Importacion;

/** Consulta el estado de una importación: sirve para saber si una pendiente ya se consolidó. */
public final class ConsultarImportacion {

  private final ImportacionesRepositorio importaciones;

  public ConsultarImportacion(ImportacionesRepositorio importaciones) {
    this.importaciones = importaciones;
  }

  /** @throws NoEncontradoException si no existe */
  public Importacion ejecutar(UUID id) {
    return importaciones
        .buscar(id)
        .orElseThrow(() -> new NoEncontradoException("No existe esa importación."));
  }
}
