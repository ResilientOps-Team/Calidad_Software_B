package pe.ated.padron.domain;

import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

/**
 * Una página de productores que cumplen un filtro.
 *
 * @param total productores que cumplen el filtro, en todas las páginas
 * @param pagina empieza en 1
 */
public record PaginaProductores(List<Productor> items, long total, int pagina, int tamano) {

  public PaginaProductores {
    items = List.copyOf(items);
  }

  /** Un productor agrario con su correo, que es lo que necesita notificaciones. */
  public record Productor(
      UUID ciudadanoId, String cultivo, String region, String correo, BigDecimal hectareas) {}
}
