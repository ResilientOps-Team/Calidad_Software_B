package pe.ated.padron.application;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.IdentityHashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;
import pe.ated.padron.application.puertos.CiudadanosRepositorio;
import pe.ated.padron.application.puertos.ImportacionesRepositorio;
import pe.ated.padron.application.puertos.ProductoresRepositorio;
import pe.ated.padron.application.puertos.RegistrosRepositorio;
import pe.ated.padron.application.puertos.UnidadDeTrabajo;
import pe.ated.padron.domain.Ciudadano;
import pe.ated.padron.domain.Consolidacion;
import pe.ated.padron.domain.Consolidacion.Grupo;
import pe.ated.padron.domain.DatosProductor;
import pe.ated.padron.domain.DniDuplicadoException;
import pe.ated.padron.domain.Importacion;
import pe.ated.padron.domain.MotorNoDisponibleException;
import pe.ated.padron.domain.PoliticaFusion;
import pe.ated.padron.domain.RegistroFuente;
import pe.ated.padron.domain.RegistroGuardado;

/**
 * Reparte los registros de una importación entre personas: las que ya existían y las nuevas. Es
 * idempotente: una importación ya completada se devuelve tal cual.
 *
 * <p>Todo ocurre en una sola transacción, así que una importación o se consolida entera o no deja
 * rastro. Una sola consolidación a la vez en esta instancia: así dos importaciones no crean dos
 * veces a la misma persona sin DNI (con DNI lo impide además la restricción única de la base).
 */
public final class ConsolidarImportacion {

  /** Cuántas veces se repite si otra instancia creó a la misma persona a la vez. */
  static final int INTENTOS = 3;

  private final ImportacionesRepositorio importaciones;
  private final RegistrosRepositorio registros;
  private final CiudadanosRepositorio ciudadanos;
  private final ProductoresRepositorio productores;
  private final UnidadDeTrabajo unidad;
  private final PoliticaFusion politica;
  private final Clock reloj;
  private final Object cerrojo = new Object();

  public ConsolidarImportacion(
      ImportacionesRepositorio importaciones,
      RegistrosRepositorio registros,
      CiudadanosRepositorio ciudadanos,
      ProductoresRepositorio productores,
      UnidadDeTrabajo unidad,
      PoliticaFusion politica,
      Clock reloj) {
    this.importaciones = importaciones;
    this.registros = registros;
    this.ciudadanos = ciudadanos;
    this.productores = productores;
    this.unidad = unidad;
    this.politica = politica;
    this.reloj = reloj;
  }

  /**
   * @return la importación, ya completada
   * @throws NoEncontradoException si no existe
   * @throws MotorNoDisponibleException si hay que consultar al motor y no responde: la importación
   *     sigue pendiente, sin cambios
   */
  public Importacion ejecutar(UUID importacionId) {
    synchronized (cerrojo) {
      for (int intento = 1; ; intento++) {
        try {
          return unidad.ejecutar(() -> consolidar(importacionId));
        } catch (DniDuplicadoException e) {
          if (intento == INTENTOS) {
            throw e;
          }
        }
      }
    }
  }

  private Importacion consolidar(UUID importacionId) {
    Importacion importacion =
        importaciones
            .buscar(importacionId)
            .orElseThrow(() -> new NoEncontradoException("No existe esa importación."));
    if (!importacion.estaPendiente()) {
      return importacion;
    }
    Instant ahora = reloj.instant();
    List<RegistroGuardado> guardados = registros.pendientes(importacionId);
    List<RegistroFuente> lote = guardados.stream().map(RegistroGuardado::registro).toList();

    List<Ciudadano> existentes = ciudadanos.candidatos(dnisDe(lote), fechasDe(lote));
    Consolidacion consolidacion = politica.consolidar(lote, existentes);
    Map<UUID, Ciudadano> existentesPorId =
        existentes.stream().collect(Collectors.toMap(Ciudadano::id, Function.identity()));
    // Los grupos traen los mismos objetos que se pasaron: así se sabe a qué fila guardada
    // corresponde cada registro, aunque dos filas sean idénticas.
    Map<RegistroFuente, UUID> idDeFila = new IdentityHashMap<>();
    guardados.forEach(g -> idDeFila.put(g.registro(), g.id()));

    Map<UUID, UUID> personaPorFila = new HashMap<>();
    List<Ciudadano> nuevas = new ArrayList<>();
    Map<UUID, DatosProductor> productoresPorPersona = new LinkedHashMap<>();
    int fusionados = 0;
    for (Grupo grupo : consolidacion.grupos()) {
      UUID personaId;
      if (grupo.esNuevo()) {
        Ciudadano nueva = Ciudadano.nuevo(UUID.randomUUID(), grupo.registros());
        nuevas.add(nueva);
        personaId = nueva.id();
        fusionados += grupo.registros().size() - 1;
      } else {
        Ciudadano actual = existentesPorId.get(grupo.ciudadanoExistente());
        Ciudadano completa = actual.completarCon(grupo.registros());
        if (!completa.equals(actual)) {
          ciudadanos.actualizar(completa);
        }
        personaId = actual.id();
        fusionados += grupo.registros().size();
      }
      grupo.registros().forEach(r -> personaPorFila.put(idDeFila.get(r), personaId));
      DatosProductor productor = productorDe(grupo.registros());
      if (productor != null) {
        productoresPorPersona.put(personaId, productor);
      }
    }
    // Las personas primero: los registros y los productores las referencian.
    if (!nuevas.isEmpty()) {
      ciudadanos.crearTodas(nuevas, ahora);
    }
    if (!productoresPorPersona.isEmpty()) {
      productores.guardarTodos(productoresPorPersona);
    }
    registros.asociar(personaPorFila);

    Importacion completada = importacion.completada(nuevas.size(), fusionados, ahora);
    importaciones.actualizar(completada);
    return completada;
  }

  private static Set<String> dnisDe(List<RegistroFuente> lote) {
    Set<String> dnis = new HashSet<>();
    lote.stream().map(RegistroFuente::dni).filter(Objects::nonNull).forEach(dnis::add);
    return dnis;
  }

  private static Set<LocalDate> fechasDe(List<RegistroFuente> lote) {
    Set<LocalDate> fechas = new HashSet<>();
    lote.stream().map(RegistroFuente::fechaNacimiento).filter(Objects::nonNull).forEach(fechas::add);
    return fechas;
  }

  /**
   * Los datos de productor de una persona: el cultivo y la región del primer registro que los trae
   * y, de entre todos, el primer correo, celular y superficie que haya.
   */
  private static DatosProductor productorDe(List<RegistroFuente> registros) {
    List<DatosProductor> productores =
        registros.stream().map(RegistroFuente::productor).filter(Objects::nonNull).toList();
    if (productores.isEmpty()) {
      return null;
    }
    DatosProductor base = productores.get(0);
    return new DatosProductor(
        base.cultivo(),
        base.departamento(),
        primero(productores, DatosProductor::hectareas),
        primero(productores, DatosProductor::celular),
        primero(productores, DatosProductor::correo));
  }

  private static <T> T primero(List<DatosProductor> productores, Function<DatosProductor, T> campo) {
    return productores.stream().map(campo).filter(Objects::nonNull).findFirst().orElse(null);
  }
}
