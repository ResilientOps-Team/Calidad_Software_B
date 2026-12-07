package pe.ated.padron.infra;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import pe.ated.padron.application.puertos.CalidadRepositorio;
import pe.ated.padron.application.puertos.CiudadanosRepositorio;
import pe.ated.padron.application.puertos.ImportacionesRepositorio;
import pe.ated.padron.application.puertos.RegistrosRepositorio;
import pe.ated.padron.domain.Ciudadano;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Importacion;
import pe.ated.padron.domain.ReporteCalidad;
import pe.ated.padron.domain.RegistroFuente;
import pe.ated.padron.domain.RegistroGuardado;

class JdbcCalidadIT extends BaseDeDatosIT {

  @Autowired private CalidadRepositorio calidad;
  @Autowired private ImportacionesRepositorio importaciones;
  @Autowired private RegistrosRepositorio registros;
  @Autowired private CiudadanosRepositorio ciudadanos;

  private static RegistroFuente registro(
      Fuente fuente,
      String codigo,
      String dni,
      String paterno,
      String materno,
      LocalDate fecha,
      Set<String> inconsistencias) {
    return new RegistroFuente(
        fuente,
        codigo,
        dni,
        "ANA",
        paterno,
        materno,
        fecha,
        "150101",
        null,
        Map.of(),
        inconsistencias);
  }

  @Test
  void sinDatosElReporteEstaEnCero() {
    ReporteCalidad reporte = calidad.generar(Datos.AHORA);

    assertThat(reporte.generadoEn()).isEqualTo(Datos.AHORA);
    assertThat(reporte.registrosImportados()).isZero();
    assertThat(reporte.ciudadanosUnicos()).isZero();
    assertThat(reporte.duplicados()).isZero();
    assertThat(reporte.inconsistenciasTotal()).isZero();
    assertThat(reporte.inconsistenciasPorTipo()).isEmpty();
    assertThat(reporte.completitud()).isZero();
    assertThat(reporte.completitudPorCampo()).isEmpty();
    assertThat(reporte.porFuente()).isEmpty();
    assertThat(reporte.importacionesPendientes()).isZero();
  }

  @Test
  void cuentaDuplicadosInconsistenciasYCompletitud() {
    Importacion minsa = Datos.importacion(Fuente.MINSA, Datos.AHORA);
    Importacion produce = Datos.importacion(Fuente.PRODUCE, Datos.AHORA.plusSeconds(1));
    Importacion pendiente = Datos.importacion(Fuente.MINAGRI, Datos.AHORA.plusSeconds(2));
    importaciones.crear(minsa);
    importaciones.crear(produce);
    importaciones.crear(pendiente);
    importaciones.actualizar(minsa.completada(1, 0, Datos.AHORA.plusSeconds(3)));
    importaciones.actualizar(produce.completada(0, 1, Datos.AHORA.plusSeconds(4)));
    LocalDate nacimiento = Datos.NACIMIENTO;

    // Ana está en MINSA y en PRODUCE (un duplicado); el registro de MINAGRI sigue pendiente.
    registros.insertar(
        minsa.id(),
        Datos.AHORA,
        List.of(registro(Fuente.MINSA, "M-1", "42388604", "TORRES", "RAMOS", nacimiento, Set.of())));
    registros.insertar(
        produce.id(),
        Datos.AHORA,
        List.of(
            registro(
                Fuente.PRODUCE,
                "P-1",
                null,
                "TORRES",
                null,
                nacimiento,
                Set.of("dni_faltante", "apellido_materno_faltante"))));
    registros.insertar(
        pendiente.id(),
        Datos.AHORA,
        List.of(registro(Fuente.MINAGRI, "A-1", null, "SOTO", "LEON", null, Set.of("dni_faltante"))));
    Ciudadano ana = Datos.ciudadano("42388604", "ANA", "TORRES", nacimiento);
    ciudadanos.crear(ana, Datos.AHORA);
    List<RegistroGuardado> consolidados = new ArrayList<>(registros.pendientes(minsa.id()));
    consolidados.addAll(registros.pendientes(produce.id()));
    Map<UUID, UUID> aAna = new HashMap<>();
    consolidados.forEach(g -> aAna.put(g.id(), ana.id()));
    registros.asociar(aAna);

    ReporteCalidad reporte = calidad.generar(Datos.AHORA.plusSeconds(10));

    assertThat(reporte.registrosImportados()).isEqualTo(3);
    assertThat(reporte.ciudadanosUnicos()).isEqualTo(1);
    assertThat(reporte.duplicados()).isEqualTo(1);
    assertThat(reporte.importacionesPendientes()).isEqualTo(1);
    assertThat(reporte.inconsistenciasTotal()).isEqualTo(2);
    assertThat(reporte.inconsistenciasPorTipo())
        .containsOnly(
            Map.entry("dni_faltante", 2L), Map.entry("apellido_materno_faltante", 1L));
    // 3 registros: DNI en 1, nombres y paterno en 3, materno en 2, fecha en 2, ubigeo en 3.
    assertThat(reporte.completitudPorCampo())
        .containsOnly(
            Map.entry("dni", 33.3),
            Map.entry("nombres", 100.0),
            Map.entry("apellido_paterno", 100.0),
            Map.entry("apellido_materno", 66.7),
            Map.entry("fecha_nacimiento", 66.7),
            Map.entry("ubigeo", 100.0));
    assertThat(reporte.completitud()).isEqualTo(77.8); // (1 + 3 + 3 + 2 + 2 + 3) de 18 campos
    assertThat(reporte.porFuente())
        .containsExactly(
            new ReporteCalidad.PorFuente(Fuente.MINSA, 1, 100.0),
            new ReporteCalidad.PorFuente(Fuente.PRODUCE, 1, 66.7),
            new ReporteCalidad.PorFuente(Fuente.MINAGRI, 1, 66.7));
  }
}
