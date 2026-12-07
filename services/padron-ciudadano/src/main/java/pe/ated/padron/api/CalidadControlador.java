package pe.ated.padron.api;

import jakarta.servlet.http.HttpServletRequest;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
import pe.ated.chasis.seguridad.Seguridad;
import pe.ated.padron.api.Respuestas.ReporteCalidadDto;
import pe.ated.padron.application.ConsultarCalidad;

/** {@code GET /api/v1/calidad-datos}: duplicados, inconsistencias y completitud. */
@RestController
class CalidadControlador {

  private final ConsultarCalidad calidad;

  CalidadControlador(ConsultarCalidad calidad) {
    this.calidad = calidad;
  }

  @GetMapping("/api/v1/calidad-datos")
  ReporteCalidadDto obtener(HttpServletRequest peticion) {
    Seguridad.exigirRol(peticion, Solicitudes.CUALQUIER_ROL);
    return ReporteCalidadDto.de(calidad.ejecutar());
  }
}
