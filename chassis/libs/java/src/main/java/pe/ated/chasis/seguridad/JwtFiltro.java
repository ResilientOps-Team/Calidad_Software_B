package pe.ated.chasis.seguridad;

import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.time.Instant;
import org.springframework.web.filter.OncePerRequestFilter;
import pe.ated.chasis.problema.ProblemaHttp;
import pe.ated.chasis.traza.Traza;

/**
 * Exige {@code Authorization: Bearer <JWT>} en las rutas de la API (por defecto, las que empiezan
 * con {@code /api/}). {@code /health}, {@code /ready} y {@code /metrics} no exigen token.
 *
 * <p>Si falta el token, está vencido o su firma no es válida, responde 401 en formato Problem
 * Details. Si no hay secreto configurado, rechaza todas las peticiones a la API: es más seguro que
 * dejarlas pasar.
 */
public class JwtFiltro extends OncePerRequestFilter {

  private static final String ESQUEMA = "Bearer ";

  private final ObjectMapper mapper;
  private final Jwt jwt;
  private final String prefijo;

  /**
   * @param secreto secreto HS256 ({@code ATED_JWT_SECRET}); vacío rechaza toda petición a la API
   * @param emisor claim {@code iss} esperado
   * @param prefijo prefijo de las rutas protegidas
   */
  public JwtFiltro(ObjectMapper mapper, String secreto, String emisor, String prefijo) {
    this.mapper = mapper;
    this.jwt = secreto == null || secreto.isBlank() ? null : new Jwt(mapper, secreto, emisor);
    this.prefijo = prefijo;
  }

  @Override
  protected boolean shouldNotFilter(HttpServletRequest peticion) {
    return !peticion.getRequestURI().startsWith(prefijo);
  }

  @Override
  protected void doFilterInternal(
      HttpServletRequest peticion, HttpServletResponse respuesta, FilterChain cadena)
      throws ServletException, IOException {
    String cabecera = peticion.getHeader("Authorization");
    if (jwt == null) {
      rechazar(peticion, respuesta, "La autenticación no está configurada en el servicio.");
      return;
    }
    if (cabecera == null || !cabecera.regionMatches(true, 0, ESQUEMA, 0, ESQUEMA.length())) {
      rechazar(peticion, respuesta, "Falta la cabecera Authorization con un JWT.");
      return;
    }
    try {
      Identidad identidad = jwt.verificar(cabecera.substring(ESQUEMA.length()).strip(), Instant.now());
      peticion.setAttribute(Seguridad.ATRIBUTO_IDENTIDAD, identidad);
    } catch (Jwt.TokenInvalido e) {
      rechazar(peticion, respuesta, "Token inválido: " + e.getMessage() + ".");
      return;
    }
    cadena.doFilter(peticion, respuesta);
  }

  private void rechazar(HttpServletRequest peticion, HttpServletResponse respuesta, String detalle)
      throws IOException {
    respuesta.setHeader("WWW-Authenticate", "Bearer");
    String traceId =
        peticion.getAttribute(Traza.ATRIBUTO) instanceof Traza t
            ? t.traceId()
            : Traza.nuevoTraceId();
    ProblemaHttp.escribir(respuesta, mapper, 401, detalle, traceId);
  }
}
