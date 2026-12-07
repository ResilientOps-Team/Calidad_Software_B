package pe.ated.padron.application.puertos;

import java.time.Instant;
import java.time.LocalDate;
import java.util.Collection;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import pe.ated.padron.domain.Ciudadano;
import pe.ated.padron.domain.CiudadanoGuardado;
import pe.ated.padron.domain.DniDuplicadoException;

/** Dónde se guardan las personas del padrón. */
public interface CiudadanosRepositorio {

  /**
   * Guarda una persona nueva.
   *
   * @throws DniDuplicadoException si ya existe otra persona con el mismo DNI
   */
  void crear(Ciudadano ciudadano, Instant creadoEn);

  /** @throws DniDuplicadoException si el DNI que se le agrega ya es de otra persona */
  void actualizar(Ciudadano ciudadano);

  Optional<CiudadanoGuardado> buscar(UUID id);

  Optional<CiudadanoGuardado> buscarPorDni(String dni);

  /** Las personas que tienen alguno de estos DNI o alguna de estas fechas de nacimiento. */
  List<Ciudadano> candidatos(Collection<String> dnis, Collection<LocalDate> fechasDeNacimiento);
}
