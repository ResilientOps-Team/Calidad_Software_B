package pe.ated.chasis.salud;

import java.time.Duration;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
import pe.ated.chasis.config.IdentidadServicio;

/**
 * {@code GET /health} (el proceso está vivo) y {@code GET /ready} (las dependencias responden),
 * sin autenticación, según el estándar de salud del chasis.
 */
@RestController
public class SaludControlador {

  /** Una dependencia que tarda más que esto cuenta como caída (timeout entre servicios). */
  static final Duration TIMEOUT_COMPROBACION = Duration.ofSeconds(2);

  private final IdentidadServicio identidad;
  private final List<ComprobacionSalud> comprobaciones;

  public SaludControlador(IdentidadServicio identidad, List<ComprobacionSalud> comprobaciones) {
    this.identidad = identidad;
    this.comprobaciones = List.copyOf(comprobaciones);
  }

  /** Liveness: no consulta dependencias. */
  @GetMapping("/health")
  public Map<String, String> salud() {
    return cuerpo("UP");
  }

  /** Readiness: 200 si todas las dependencias responden; 503 si alguna falla. */
  @GetMapping("/ready")
  public ResponseEntity<Map<String, Object>> preparado() {
    Map<String, String> dependencias = new LinkedHashMap<>();
    boolean todasResponden = true;
    for (ComprobacionSalud comprobacion : comprobaciones) {
      boolean arriba = responde(comprobacion);
      dependencias.put(comprobacion.nombre(), arriba ? "UP" : "DOWN");
      todasResponden &= arriba;
    }
    Map<String, Object> cuerpo = new LinkedHashMap<>(cuerpo(todasResponden ? "UP" : "DOWN"));
    cuerpo.put("dependencias", dependencias);
    HttpStatus estado = todasResponden ? HttpStatus.OK : HttpStatus.SERVICE_UNAVAILABLE;
    return ResponseEntity.status(estado).body(cuerpo);
  }

  private Map<String, String> cuerpo(String estado) {
    Map<String, String> cuerpo = new LinkedHashMap<>();
    cuerpo.put("status", estado);
    cuerpo.put("service", identidad.servicio());
    cuerpo.put("version", identidad.version());
    cuerpo.put("node", identidad.nodo());
    return cuerpo;
  }

  private static boolean responde(ComprobacionSalud comprobacion) {
    try {
      return CompletableFuture.supplyAsync(comprobacion::responde)
          .get(TIMEOUT_COMPROBACION.toMillis(), TimeUnit.MILLISECONDS);
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
      return false;
    } catch (Exception e) {
      return false;
    }
  }
}
