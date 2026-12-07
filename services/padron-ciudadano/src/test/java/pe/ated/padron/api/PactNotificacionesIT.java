package pe.ated.padron.api;

import au.com.dius.pact.provider.junit5.HttpTestTarget;
import au.com.dius.pact.provider.junit5.PactVerificationContext;
import au.com.dius.pact.provider.junit5.PactVerificationInvocationContextProvider;
import au.com.dius.pact.provider.junitsupport.Provider;
import au.com.dius.pact.provider.junitsupport.State;
import au.com.dius.pact.provider.junitsupport.loader.PactFolder;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.TestTemplate;
import org.junit.jupiter.api.extension.ExtendWith;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.web.server.LocalServerPort;
import pe.ated.padron.application.puertos.CiudadanosRepositorio;
import pe.ated.padron.application.puertos.ProductoresRepositorio;
import pe.ated.padron.domain.Ciudadano;
import pe.ated.padron.domain.DatosProductor;
import pe.ated.padron.infra.BaseDeDatosIT;

/**
 * Contrato del padrón como <b>proveedor</b> de {@code notificaciones} (PAD-14, NOT-06): el pact que
 * escribió notificaciones ({@code pacts/notificaciones.json}) se verifica contra el servicio real,
 * con CockroachDB, preparando en cada interacción el estado de datos que ese pact pide.
 *
 * <p>Si un cambio de la API rompe lo que notificaciones usa de {@code GET /productores}, esta
 * prueba falla antes del merge.
 */
@Provider("padron-ciudadano")
@PactFolder("pacts")
class PactNotificacionesIT extends BaseDeDatosIT {

  @LocalServerPort private int puerto;
  @Autowired private CiudadanosRepositorio ciudadanos;
  @Autowired private ProductoresRepositorio productores;

  @BeforeEach
  void apuntarAlServicio(PactVerificationContext contexto) {
    contexto.setTarget(new HttpTestTarget("localhost", puerto));
  }

  @TestTemplate
  @ExtendWith(PactVerificationInvocationContextProvider.class)
  void verificarElPactDeNotificaciones(PactVerificationContext contexto) {
    contexto.verifyInteraction();
  }

  @State("el segmento fresa en Puno tiene productores y un total")
  void unSegmentoConVariosProductores() {
    for (int i = 1; i <= 3; i++) {
      productor("fresa", "PUNO", "productor" + i + "@ejemplo.pe", "4000000" + i);
    }
    // Y uno de otro cultivo y región, que no cuenta.
    productor("papa", "CUSCO", "otro@ejemplo.pe", "40000009");
  }

  @State("existen productores de fresa en Puno")
  void productoresDeFresaEnPuno() {
    productor("fresa", "PUNO", "productor1@ejemplo.pe", "40000001");
    productor("fresa", "PUNO", "productor2@ejemplo.pe", "40000002");
  }

  private void productor(String cultivo, String region, String correo, String dni) {
    UUID id = UUID.randomUUID();
    ciudadanos.crear(
        new Ciudadano(id, dni, "PRODUCTOR", "DE PRUEBA", null, null, null),
        Instant.parse("2026-12-07T10:00:00Z"));
    productores.guardar(
        id, new DatosProductor(cultivo, region, new BigDecimal("1.50"), null, correo));
  }
}
