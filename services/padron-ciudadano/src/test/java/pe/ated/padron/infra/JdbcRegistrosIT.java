package pe.ated.padron.infra;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.stream.IntStream;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.dao.DataIntegrityViolationException;
import pe.ated.padron.application.puertos.CiudadanosRepositorio;
import pe.ated.padron.application.puertos.ImportacionesRepositorio;
import pe.ated.padron.application.puertos.RegistrosRepositorio;
import pe.ated.padron.domain.Ciudadano;
import pe.ated.padron.domain.DatosProductor;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Importacion;
import pe.ated.padron.domain.RegistroFuente;
import pe.ated.padron.domain.RegistroGuardado;

class JdbcRegistrosIT extends BaseDeDatosIT {

  @Autowired private RegistrosRepositorio registros;
  @Autowired private ImportacionesRepositorio importaciones;
  @Autowired private CiudadanosRepositorio ciudadanos;

  private Importacion nuevaImportacion(Fuente fuente) {
    Importacion importacion = Datos.importacion(fuente, Datos.AHORA);
    importaciones.crear(importacion);
    return importacion;
  }

  @Test
  void guardaTodosLosCamposDeUnRegistroYLosDevuelveIguales() {
    Importacion importacion = nuevaImportacion(Fuente.MINAGRI);
    RegistroFuente completo =
        new RegistroFuente(
            Fuente.MINAGRI,
            "MINAGRI-0000007",
            "42388604",
            "ANA MARIA",
            "TORRES",
            "RAMOS",
            LocalDate.of(1985, 3, 14),
            "150101",
            new DatosProductor(
                "maiz", "LIMA", new BigDecimal("12.50"), "987654321", "ana@example.org"),
            Map.of("DNI", "42388604", "Cultivo", "Maíz", "Hectáreas", "12,5"),
            Set.of("apellidos_juntos", "espacios_extra"));

    registros.insertar(importacion.id(), Datos.AHORA, List.of(completo));

    List<RegistroGuardado> guardados = registros.pendientes(importacion.id());
    assertThat(guardados).hasSize(1);
    assertThat(guardados.get(0).registro()).isEqualTo(completo);
    assertThat(guardados.get(0).importacionId()).isEqualTo(importacion.id());
    assertThat(guardados.get(0).fechaImportacion()).isEqualTo(Datos.AHORA);
    assertThat(guardados.get(0).ciudadanoId()).isNull();
  }

  @Test
  void guardaUnRegistroMinimoConNulosYSinProductor() {
    Importacion importacion = nuevaImportacion(Fuente.MINSA);
    RegistroFuente minimo =
        new RegistroFuente(
            Fuente.MINSA, "MINSA-1", null, "LUIS", "PEREZ", null, null, null, null, null, null);

    registros.insertar(importacion.id(), Datos.AHORA, List.of(minimo));

    assertThat(registros.pendientes(importacion.id()).get(0).registro()).isEqualTo(minimo);
  }

  @Test
  void unCsvGrandeSeGuardaEnLotesYSeLeeEnElOrdenOriginal() {
    Importacion importacion = nuevaImportacion(Fuente.MINSA);
    int cantidad = JdbcRegistros.TAMANO_LOTE * 2 + 500;
    List<RegistroFuente> csv =
        IntStream.range(0, cantidad)
            .mapToObj(i -> Datos.registro("MINSA-%05d".formatted(i), null, "PERSONA", "N" + i))
            .toList();

    registros.insertar(importacion.id(), Datos.AHORA, csv);

    List<RegistroGuardado> guardados = registros.pendientes(importacion.id());
    assertThat(guardados).hasSize(cantidad);
    assertThat(guardados.stream().map(g -> g.registro().codigoOrigen()).toList())
        .isEqualTo(csv.stream().map(RegistroFuente::codigoOrigen).toList());
  }

  @Test
  void asociarUnRegistroLoSacaDePendientesYLoDejaEnElLinajeDeLaPersona() {
    Importacion importacion = nuevaImportacion(Fuente.MINSA);
    registros.insertar(
        importacion.id(),
        Datos.AHORA,
        List.of(
            Datos.registro("MINSA-1", "42388604", "ANA", "TORRES"),
            Datos.registro("MINSA-2", null, "ANITA", "TORRES"),
            Datos.registro("MINSA-3", null, "PEDRO", "SOTO")));
    Ciudadano ana = Datos.ciudadano("42388604", "ANA", "TORRES", Datos.NACIMIENTO);
    ciudadanos.crear(ana, Datos.AHORA);
    List<RegistroGuardado> pendientes = registros.pendientes(importacion.id());

    registros.asociar(
        Map.of(pendientes.get(0).id(), ana.id(), pendientes.get(1).id(), ana.id()));

    assertThat(registros.pendientes(importacion.id()))
        .extracting(g -> g.registro().codigoOrigen())
        .containsExactly("MINSA-3");
    assertThat(registros.deCiudadano(ana.id()))
        .extracting(g -> g.registro().codigoOrigen())
        .containsExactly("MINSA-1", "MINSA-2");
    assertThat(registros.deCiudadano(ana.id())).allMatch(g -> ana.id().equals(g.ciudadanoId()));
  }

  @Test
  void asociarSinRegistrosNoHaceNada() {
    registros.asociar(Map.of());

    assertThat(jdbc.queryForObject("SELECT count(*) FROM registros_fuente", Long.class)).isZero();
  }

  @Test
  void elLinajeVaDelRegistroMasAntiguoAlMasReciente() {
    Importacion vieja = nuevaImportacion(Fuente.MINSA);
    Importacion nueva = nuevaImportacion(Fuente.PRODUCE);
    registros.insertar(
        nueva.id(), Datos.AHORA.plusSeconds(100), List.of(Datos.registro("B-1", null, "ANA", "T")));
    registros.insertar(
        vieja.id(), Datos.AHORA, List.of(Datos.registro("A-1", null, "ANA", "T")));
    Ciudadano ana = Datos.ciudadano(null, "ANA", "T", Datos.NACIMIENTO);
    ciudadanos.crear(ana, Datos.AHORA);
    Map<UUID, UUID> todos = new java.util.HashMap<>();
    List<RegistroGuardado> guardados = new ArrayList<>(registros.pendientes(nueva.id()));
    guardados.addAll(registros.pendientes(vieja.id()));
    guardados.forEach(g -> todos.put(g.id(), ana.id()));
    registros.asociar(todos);

    assertThat(registros.deCiudadano(ana.id()))
        .extracting(g -> g.registro().codigoOrigen())
        .containsExactly("A-1", "B-1");
  }

  @Test
  void laBaseRechazaRegistrosDeUnaImportacionQueNoExiste() {
    assertThatThrownBy(
            () ->
                registros.insertar(
                    UUID.randomUUID(),
                    Datos.AHORA,
                    List.of(Datos.registro("MINSA-1", null, "ANA", "TORRES"))))
        .isInstanceOf(DataIntegrityViolationException.class);
  }
}
