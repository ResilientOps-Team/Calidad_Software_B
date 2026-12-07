package pe.ated.padron.api;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.math.BigDecimal;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import pe.ated.padron.application.ConsultarCiudadanos.CiudadanoConLinaje;
import pe.ated.padron.domain.Ciudadano;
import pe.ated.padron.domain.Importacion;
import pe.ated.padron.domain.PaginaProductores;
import pe.ated.padron.domain.RegistroGuardado;
import pe.ated.padron.domain.ReporteCalidad;

/** Los cuerpos JSON de la API, tal como los define {@code api/openapi.yaml} (nombres en snake_case). */
final class Respuestas {

  private Respuestas() {}

  record ErrorFila(int fila, String detalle) {}

  record ImportacionDto(
      UUID id,
      String fuente,
      String estado,
      @JsonProperty("registros_leidos") int registrosLeidos,
      @JsonProperty("registros_invalidos") int registrosInvalidos,
      @JsonProperty("ciudadanos_nuevos") int ciudadanosNuevos,
      @JsonProperty("duplicados_fusionados") int duplicadosFusionados,
      List<ErrorFila> errores,
      @JsonProperty("creada_en") Instant creadaEn,
      @JsonProperty("completada_en") Instant completadaEn) {

    static ImportacionDto de(Importacion i) {
      return new ImportacionDto(
          i.id(),
          i.fuente().name(),
          i.estado().valor(),
          i.registrosLeidos(),
          i.registrosInvalidos(),
          i.ciudadanosNuevos(),
          i.duplicadosFusionados(),
          i.errores().stream().map(e -> new ErrorFila(e.fila(), e.detalle())).toList(),
          i.creadaEn(),
          i.completadaEn());
    }
  }

  record RegistroFuenteDto(
      UUID id,
      String fuente,
      @JsonProperty("codigo_origen") String codigoOrigen,
      @JsonProperty("importacion_id") UUID importacionId,
      @JsonProperty("fecha_importacion") Instant fechaImportacion,
      Map<String, String> datos) {

    static RegistroFuenteDto de(RegistroGuardado r) {
      return new RegistroFuenteDto(
          r.id(),
          r.registro().fuente().name(),
          r.registro().codigoOrigen(),
          r.importacionId(),
          r.fechaImportacion(),
          r.registro().datos());
    }
  }

  record CiudadanoDto(
      UUID id,
      String dni,
      String nombres,
      @JsonProperty("apellido_paterno") String apellidoPaterno,
      @JsonProperty("apellido_materno") String apellidoMaterno,
      @JsonProperty("fecha_nacimiento") LocalDate fechaNacimiento,
      String ubigeo,
      List<RegistroFuenteDto> fuentes,
      @JsonProperty("creado_en") Instant creadoEn) {

    static CiudadanoDto de(CiudadanoConLinaje c) {
      Ciudadano p = c.ciudadano().ciudadano();
      return new CiudadanoDto(
          p.id(),
          p.dni(),
          p.nombres(),
          p.apellidoPaterno(),
          p.apellidoMaterno(),
          p.fechaNacimiento(),
          p.ubigeo(),
          c.fuentes().stream().map(RegistroFuenteDto::de).toList(),
          c.ciudadano().creadoEn());
    }
  }

  /** {@code id} es el del productor, que coincide con el de la persona (hay uno por persona). */
  record ProductorDto(
      String id,
      @JsonProperty("ciudadano_id") UUID ciudadanoId,
      String cultivo,
      String region,
      String correo,
      BigDecimal hectareas) {}

  record PaginaProductoresDto(List<ProductorDto> items, long total, int pagina, int tamano) {

    static PaginaProductoresDto de(PaginaProductores p) {
      return new PaginaProductoresDto(
          p.items().stream()
              .map(
                  x ->
                      new ProductorDto(
                          x.ciudadanoId().toString(),
                          x.ciudadanoId(),
                          x.cultivo(),
                          x.region(),
                          x.correo(),
                          x.hectareas()))
              .toList(),
          p.total(),
          p.pagina(),
          p.tamano());
    }
  }

  record Inconsistencias(long total, @JsonProperty("por_tipo") Map<String, Long> porTipo) {}

  record PorFuenteDto(String fuente, long registros, double completitud) {}

  record ReporteCalidadDto(
      @JsonProperty("generado_en") Instant generadoEn,
      @JsonProperty("registros_importados") long registrosImportados,
      @JsonProperty("ciudadanos_unicos") long ciudadanosUnicos,
      long duplicados,
      Inconsistencias inconsistencias,
      double completitud,
      @JsonProperty("completitud_por_campo") Map<String, Double> completitudPorCampo,
      @JsonProperty("por_fuente") List<PorFuenteDto> porFuente,
      @JsonProperty("importaciones_pendientes") long importacionesPendientes) {

    static ReporteCalidadDto de(ReporteCalidad r) {
      return new ReporteCalidadDto(
          r.generadoEn(),
          r.registrosImportados(),
          r.ciudadanosUnicos(),
          r.duplicados(),
          new Inconsistencias(r.inconsistenciasTotal(), r.inconsistenciasPorTipo()),
          r.completitud(),
          r.completitudPorCampo(),
          r.porFuente().stream()
              .map(f -> new PorFuenteDto(f.fuente().name(), f.registros(), f.completitud()))
              .toList(),
          r.importacionesPendientes());
    }
  }
}
