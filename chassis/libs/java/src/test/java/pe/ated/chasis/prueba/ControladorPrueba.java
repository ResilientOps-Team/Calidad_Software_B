package pe.ated.chasis.prueba;

import jakarta.servlet.http.HttpServletRequest;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import pe.ated.chasis.problema.ProblemaException;
import pe.ated.chasis.seguridad.Identidad;
import pe.ated.chasis.seguridad.Rol;
import pe.ated.chasis.seguridad.Seguridad;

@RestController
class ControladorPrueba {

  @GetMapping("/api/v1/items/{id}")
  Map<String, String> item(@PathVariable String id, HttpServletRequest peticion) {
    Identidad identidad = Seguridad.identidad(peticion).orElseThrow();
    return Map.of("id", id, "usuario", identidad.usuario(), "rol", identidad.rol().valor());
  }

  @GetMapping("/api/v1/solo-operador")
  Map<String, String> soloOperador(HttpServletRequest peticion) {
    return Map.of("usuario", Seguridad.exigirRol(peticion, Rol.OPERADOR).usuario());
  }

  @GetMapping("/api/v1/falla")
  String falla() {
    throw new IllegalStateException("dato secreto: DNI 12345678");
  }

  @GetMapping("/api/v1/invalido")
  String invalido() {
    throw new ProblemaException(
        422,
        "1 error en la petición",
        List.of(new ProblemaException.Detalle("#/dni", "debe tener 8 dígitos")));
  }

  @GetMapping("/api/v1/requerido")
  String requerido(@RequestParam String cultivo) {
    return cultivo;
  }
}
