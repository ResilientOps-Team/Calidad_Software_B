package pe.ated.padron.api;

import jakarta.servlet.http.HttpServletRequest;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.net.URI;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;
import pe.ated.chasis.problema.ProblemaException;
import pe.ated.chasis.problema.ProblemaException.Detalle;
import pe.ated.chasis.seguridad.Rol;
import pe.ated.chasis.seguridad.Seguridad;
import pe.ated.padron.api.Respuestas.ImportacionDto;
import pe.ated.padron.application.ConsultarImportacion;
import pe.ated.padron.application.ImportarFuente;
import pe.ated.padron.application.fuentes.CsvInvalidoException;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Importacion;

/** {@code POST /api/v1/importaciones} y {@code GET /api/v1/importaciones/{id}}. */
@RestController
@RequestMapping("/api/v1/importaciones")
class ImportacionesControlador {

  private final ImportarFuente importar;
  private final ConsultarImportacion consulta;

  ImportacionesControlador(ImportarFuente importar, ConsultarImportacion consulta) {
    this.importar = importar;
    this.consulta = consulta;
  }

  /** Importa un CSV: 201 si quedó consolidado, 202 si el motor no respondió y quedó pendiente. */
  @PostMapping(consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
  ResponseEntity<ImportacionDto> crear(
      HttpServletRequest peticion,
      @RequestParam("archivo") MultipartFile archivo,
      @RequestParam(value = "fuente", required = false) String fuente) {
    Seguridad.exigirRol(peticion, Rol.OPERADOR);
    Optional<Fuente> declarada = fuenteDeclarada(fuente);
    Importacion importacion;
    try {
      importacion = importar.ejecutar(archivo.getBytes(), declarada);
    } catch (CsvInvalidoException e) {
      throw new ProblemaException(
          422, "1 error en la petición", List.of(new Detalle("#/archivo", e.getMessage())));
    } catch (IOException e) {
      throw new UncheckedIOException(e);
    }
    ImportacionDto cuerpo = ImportacionDto.de(importacion);
    if (importacion.estaPendiente()) {
      return ResponseEntity.status(HttpStatus.ACCEPTED).body(cuerpo);
    }
    return ResponseEntity.created(URI.create("/api/v1/importaciones/" + importacion.id()))
        .body(cuerpo);
  }

  @GetMapping("/{id}")
  ImportacionDto obtener(HttpServletRequest peticion, @PathVariable UUID id) {
    Seguridad.exigirRol(peticion, Solicitudes.CUALQUIER_ROL);
    return ImportacionDto.de(Solicitudes.conNoEncontrado(() -> consulta.ejecutar(id)));
  }

  private static Optional<Fuente> fuenteDeclarada(String fuente) {
    if (fuente == null || fuente.isBlank()) {
      return Optional.empty();
    }
    return Optional.of(
        Fuente.desdeTexto(fuente)
            .orElseThrow(
                () ->
                    new ProblemaException(
                        422,
                        "1 error en la petición",
                        List.of(
                            new Detalle(
                                "#/fuente", "debe ser MINAGRI, MINSA o PRODUCE")))));
  }
}
