/// Creación de una campaña y seguimiento de su avance en vivo (CU-06).
library;

import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/campana.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter/foundation.dart';

/// Crea una campaña y consulta su avance hasta que termina.
///
/// La creación nunca se reintenta sola: el cliente HTTP no reintenta un
/// `POST`, así que una campaña no se envía dos veces. El avance se consulta
/// cada [intervalo] (RNF-APP-17) y se deja de consultar cuando la campaña
/// queda completada o fallida (observación C-11 de la revisión de
/// contratos).
class SeguimientoCampana extends ChangeNotifier {
  /// [esperar] hace la pausa entre consultas; las pruebas la reemplazan.
  SeguimientoCampana(
    this._repositorio, {
    this.intervalo = const Duration(seconds: 2),
    Esperar? esperar,
  }) : _esperar = esperar ?? Future<void>.delayed;

  final RepositorioCampanas _repositorio;
  final Esperar _esperar;

  /// Tiempo entre dos consultas del avance.
  final Duration intervalo;

  bool _creando = false;
  bool _cerrado = false;
  int _ultimoSeguimiento = 0;
  Campana? _campana;
  Problema? _error;

  /// `true` mientras se espera la respuesta del `POST`.
  bool get creando => _creando;

  /// La campaña creada con su último avance, o `null` antes de crearla.
  Campana? get campana => _campana;

  /// Por qué falló la creación o la última consulta del avance.
  Problema? get error => _error;

  /// Crea la campaña y, si se creó, sigue su avance hasta que termine.
  Future<void> crear(NuevaCampana nueva) async {
    _creando = true;
    _error = null;
    _avisar();
    try {
      _campana = await _repositorio.crear(nueva);
    } on ErrorApi catch (fallo) {
      _error = fallo.problema;
    }
    _creando = false;
    _avisar();
    await _seguir();
  }

  /// Deja de seguir la campaña actual para crear otra.
  void reiniciar() {
    _ultimoSeguimiento++;
    _campana = null;
    _error = null;
    _avisar();
  }

  @override
  void dispose() {
    _cerrado = true;
    super.dispose();
  }

  Future<void> _seguir() async {
    final seguimiento = ++_ultimoSeguimiento;
    var actual = _campana;
    while (actual != null && !actual.terminada && _sigue(seguimiento)) {
      await _esperar(intervalo);
      if (!_sigue(seguimiento)) return;
      try {
        actual = await _repositorio.obtener(actual.id);
        _campana = actual;
        _error = null;
      } on ErrorApi catch (fallo) {
        _error = fallo.problema;
      }
      _avisar();
    }
  }

  bool _sigue(int seguimiento) =>
      !_cerrado && seguimiento == _ultimoSeguimiento;

  void _avisar() {
    if (!_cerrado) notifyListeners();
  }
}
