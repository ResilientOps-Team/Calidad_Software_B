package pe.ated.chasis.seguridad;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockHttpServletRequest;
import pe.ated.chasis.problema.ProblemaException;

class SeguridadTest {

  private final MockHttpServletRequest peticion = new MockHttpServletRequest();

  @Test
  void sinIdentidadNoHayNadie() {
    assertThat(Seguridad.identidad(peticion)).isEmpty();
  }

  @Test
  void devuelveLaIdentidadValidadaPorElFiltro() {
    peticion.setAttribute(Seguridad.ATRIBUTO_IDENTIDAD, new Identidad("rosa", Rol.FUNCIONARIO));

    assertThat(Seguridad.identidad(peticion)).contains(new Identidad("rosa", Rol.FUNCIONARIO));
  }

  @Test
  void exigirRolPermiteUnRolAceptado() {
    peticion.setAttribute(Seguridad.ATRIBUTO_IDENTIDAD, new Identidad("rosa", Rol.OPERADOR));

    Identidad identidad = Seguridad.exigirRol(peticion, Rol.OPERADOR, Rol.AUTORIDAD);

    assertThat(identidad.usuario()).isEqualTo("rosa");
  }

  @Test
  void exigirRolSinIdentidadResponde401() {
    assertThatThrownBy(() -> Seguridad.exigirRol(peticion, Rol.OPERADOR))
        .isInstanceOfSatisfying(ProblemaException.class, e -> assertThat(e.estado()).isEqualTo(401));
  }

  @Test
  void exigirRolConOtroRolResponde403() {
    peticion.setAttribute(Seguridad.ATRIBUTO_IDENTIDAD, new Identidad("rosa", Rol.FUNCIONARIO));

    assertThatThrownBy(() -> Seguridad.exigirRol(peticion, Rol.OPERADOR, Rol.AUTORIDAD))
        .isInstanceOfSatisfying(
            ProblemaException.class,
            e -> {
              assertThat(e.estado()).isEqualTo(403);
              assertThat(e.getMessage()).contains("operador o autoridad");
            });
  }

  @Test
  void deValorReconoceSoloLosRolesDelSistema() {
    assertThat(Rol.deValor("autoridad")).contains(Rol.AUTORIDAD);
    assertThat(Rol.deValor("AUTORIDAD")).isEmpty();
    assertThat(Rol.deValor(null)).isEmpty();
  }
}
