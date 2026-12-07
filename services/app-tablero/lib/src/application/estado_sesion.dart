/// Estado de la sesión del tablero: quién entró, con qué rol y su JWT.
///
/// El JWT vive solo en memoria (RNF-APP-20): no se guarda en el navegador y
/// se pierde al recargar la página.
library;

import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/sesion.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter/foundation.dart';

/// Aviso que ve el usuario cuando el gateway responde 401 (RNF-APP-19).
const sesionVencida = Problema(
  status: 401,
  title: 'Sesión vencida',
  detail: 'Vuelve a iniciar sesión para continuar.',
);

/// Inicia y cierra la sesión y avisa a las pantallas de cada cambio.
class EstadoSesion extends ChangeNotifier {
  /// [reloj] da la hora actual; las pruebas lo reemplazan.
  EstadoSesion(this._repositorio, {DateTime Function()? reloj})
      : _reloj = reloj ?? DateTime.now;

  final RepositorioSesion _repositorio;
  final DateTime Function() _reloj;

  Sesion? _sesion;
  bool _cargando = false;
  Problema? _error;

  /// La sesión actual, o `null` si no hay sesión o ya venció.
  Sesion? get sesion {
    final actual = _sesion;
    if (actual == null || !actual.vigenteEn(_reloj())) return null;
    return actual;
  }

  /// JWT para el cliente HTTP; `null` sin una sesión vigente.
  String? get token => sesion?.token;

  /// `true` mientras se espera la respuesta del emisor de tokens.
  bool get cargando => _cargando;

  /// Por qué falló el último inicio de sesión o por qué se cerró la sesión.
  Problema? get error => _error;

  /// Pide un JWT para [usuario], sin espacios a los lados, con el [rol].
  Future<void> iniciar({required String usuario, required Rol rol}) async {
    _cargando = true;
    _error = null;
    notifyListeners();
    try {
      _sesion = await _repositorio.iniciar(usuario: usuario.trim(), rol: rol);
    } on ErrorApi catch (fallo) {
      _error = fallo.problema;
    } finally {
      _cargando = false;
      notifyListeners();
    }
  }

  /// Cierra la sesión a pedido del usuario.
  void cerrar() {
    _sesion = null;
    _error = null;
    notifyListeners();
  }

  /// Cierra la sesión porque el gateway respondió 401 (RNF-APP-19).
  void expirar() {
    _sesion = null;
    _error = sesionVencida;
    notifyListeners();
  }
}
