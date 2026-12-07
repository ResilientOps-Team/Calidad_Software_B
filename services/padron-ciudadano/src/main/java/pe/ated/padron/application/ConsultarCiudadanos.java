package pe.ated.padron.application;

import java.util.List;
import java.util.UUID;
import pe.ated.padron.application.puertos.CiudadanosRepositorio;
import pe.ated.padron.application.puertos.RegistrosRepositorio;
import pe.ated.padron.domain.CiudadanoGuardado;
import pe.ated.padron.domain.RegistroGuardado;

/** Consulta de personas del padrón con su linaje. */
public final class ConsultarCiudadanos {

  /** Una persona y los registros de fuente de los que salió cada dato. */
  public record CiudadanoConLinaje(CiudadanoGuardado ciudadano, List<RegistroGuardado> fuentes) {}

  private final CiudadanosRepositorio ciudadanos;
  private final RegistrosRepositorio registros;

  public ConsultarCiudadanos(CiudadanosRepositorio ciudadanos, RegistrosRepositorio registros) {
    this.ciudadanos = ciudadanos;
    this.registros = registros;
  }

  /** @throws NoEncontradoException si no hay una persona con ese identificador */
  public CiudadanoConLinaje porId(UUID id) {
    return ciudadanos
        .buscar(id)
        .map(this::conLinaje)
        .orElseThrow(() -> new NoEncontradoException("No existe un ciudadano con ese identificador."));
  }

  /** @throws NoEncontradoException si no hay una persona con ese DNI */
  public CiudadanoConLinaje porDni(String dni) {
    return ciudadanos
        .buscarPorDni(dni)
        .map(this::conLinaje)
        .orElseThrow(() -> new NoEncontradoException("No existe un ciudadano con ese DNI."));
  }

  private CiudadanoConLinaje conLinaje(CiudadanoGuardado guardado) {
    return new CiudadanoConLinaje(guardado, registros.deCiudadano(guardado.ciudadano().id()));
  }
}
