package pe.ated.padron.api;

import jakarta.servlet.http.HttpServletRequest;
import java.util.UUID;
import java.util.regex.Pattern;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import pe.ated.chasis.problema.ProblemaException;
import pe.ated.chasis.seguridad.Seguridad;
import pe.ated.padron.api.Respuestas.CiudadanoDto;
import pe.ated.padron.application.ConsultarCiudadanos;

/** {@code GET /api/v1/ciudadanos/{id}} y {@code GET /api/v1/ciudadanos?dni=}. */
@RestController
@RequestMapping("/api/v1/ciudadanos")
class CiudadanosControlador {

  private static final Pattern DNI = Pattern.compile("[0-9]{8}");

  private final ConsultarCiudadanos consulta;

  CiudadanosControlador(ConsultarCiudadanos consulta) {
    this.consulta = consulta;
  }

  @GetMapping("/{id}")
  CiudadanoDto porId(HttpServletRequest peticion, @PathVariable UUID id) {
    Seguridad.exigirRol(peticion, Solicitudes.CUALQUIER_ROL);
    return CiudadanoDto.de(Solicitudes.conNoEncontrado(() -> consulta.porId(id)));
  }

  @GetMapping(params = "dni")
  CiudadanoDto porDni(HttpServletRequest peticion, @RequestParam("dni") String dni) {
    Seguridad.exigirRol(peticion, Solicitudes.CUALQUIER_ROL);
    if (!DNI.matcher(dni).matches()) {
      throw new ProblemaException(400, "El parámetro 'dni' debe tener 8 dígitos.");
    }
    return CiudadanoDto.de(Solicitudes.conNoEncontrado(() -> consulta.porDni(dni)));
  }
}
