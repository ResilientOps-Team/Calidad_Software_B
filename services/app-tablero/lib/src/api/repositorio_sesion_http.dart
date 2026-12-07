/// Inicio de sesión con el emisor de tokens de desarrollo del gateway.
library;

import 'package:app_tablero/src/api/lector_json.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/sesion.dart';
import 'package:ated_chasis/ated_chasis.dart';

class RepositorioSesionHttp implements RepositorioSesion {
  /// [reloj] da la hora actual; las pruebas lo reemplazan.
  RepositorioSesionHttp(this._cliente, {DateTime Function()? reloj})
      : _reloj = reloj ?? DateTime.now;

  final ClienteAted _cliente;
  final DateTime Function() _reloj;

  /// `POST /auth/token` con `{"usuario", "rol"}`. Responde un JWT y sus
  /// segundos de vigencia (`expires_in`).
  @override
  Future<Sesion> iniciar({required String usuario, required Rol rol}) async {
    final respuesta = await _cliente.post(
      '/auth/token',
      cuerpo: {'usuario': usuario, 'rol': rol.name},
    );
    return leerRespuesta<Sesion>(
      respuesta,
      (json) => Sesion(
        usuario: usuario,
        rol: rol,
        token: json.texto('access_token'),
        expiraEn: _reloj().add(Duration(seconds: json.entero('expires_in'))),
      ),
    );
  }
}
