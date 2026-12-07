package pe.ated.padron.api;

import jakarta.servlet.http.HttpServletRequest;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import pe.ated.chasis.seguridad.Seguridad;
import pe.ated.padron.api.Respuestas.PaginaProductoresDto;
import pe.ated.padron.application.ListarProductores;

/**
 * Productores por cultivo y región. {@code /api/v1/productores} exige un JWT; {@code /productores}
 * es la misma consulta sin token, para {@code notificaciones} dentro de la red interna de Docker
 * Compose (el gateway no la publica).
 */
@RestController
class ProductoresControlador {

  private static final String PAGINA = "1";
  private static final String TAMANO = "50";

  private final ListarProductores listar;

  ProductoresControlador(ListarProductores listar) {
    this.listar = listar;
  }

  @GetMapping("/api/v1/productores")
  PaginaProductoresDto conToken(
      HttpServletRequest peticion,
      @RequestParam(required = false) String cultivo,
      @RequestParam(required = false) String region,
      @RequestParam(defaultValue = PAGINA) int pagina,
      @RequestParam(defaultValue = TAMANO) int tamano) {
    Seguridad.exigirRol(peticion, Solicitudes.CUALQUIER_ROL);
    return consultar(cultivo, region, pagina, tamano);
  }

  @GetMapping("/productores")
  PaginaProductoresDto interno(
      @RequestParam(required = false) String cultivo,
      @RequestParam(required = false) String region,
      @RequestParam(defaultValue = PAGINA) int pagina,
      @RequestParam(defaultValue = TAMANO) int tamano) {
    return consultar(cultivo, region, pagina, tamano);
  }

  private PaginaProductoresDto consultar(String cultivo, String region, int pagina, int tamano) {
    Solicitudes.validarListaDeProductores(cultivo, region, pagina, tamano);
    return PaginaProductoresDto.de(listar.ejecutar(cultivo, region, pagina, tamano));
  }
}
