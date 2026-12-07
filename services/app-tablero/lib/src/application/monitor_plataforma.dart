/// Estado de la plataforma en vivo (CU-07, APP-09).
library;

import 'dart:async';

import 'package:app_tablero/src/application/carga.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/plataforma.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter/foundation.dart';

/// Carga el estado de la plataforma y lo actualiza cada [intervalo] mientras
/// la pantalla está abierta, para ver en vivo, por ejemplo, la caída de un
/// nodo de la base de datos.
///
/// Una actualización no borra el último estado: si falla, la pantalla sigue
/// mostrándolo junto con el error.
class MonitorPlataforma extends ChangeNotifier {
  /// [reloj] da la hora actual; las pruebas lo reemplazan.
  MonitorPlataforma(
    this._repositorio, {
    this.intervalo = const Duration(seconds: 15),
    DateTime Function()? reloj,
  }) : _reloj = reloj ?? DateTime.now;

  final RepositorioPlataforma _repositorio;
  final DateTime Function() _reloj;

  /// Tiempo entre dos actualizaciones: el intervalo con que Prometheus
  /// consulta a cada servicio.
  final Duration intervalo;

  Timer? _temporizador;
  bool _cerrado = false;
  bool _actualizando = false;
  EstadoPlataforma? _estado;
  DateTime? _actualizadoEn;
  Problema? _error;

  /// `cargando` hasta el primer estado, `error` si no se pudo obtener
  /// ninguno y `datos` desde que hay uno.
  EtapaCarga get etapa {
    if (_estado != null) return EtapaCarga.datos;
    if (_actualizando || _error == null) return EtapaCarga.cargando;
    return EtapaCarga.error;
  }

  /// El último estado obtenido.
  EstadoPlataforma? get estado => _estado;

  /// Cuándo se obtuvo el último estado.
  DateTime? get actualizadoEn => _actualizadoEn;

  /// Por qué falló la última actualización; `null` si salió bien.
  Problema? get error => _error;

  /// `true` mientras se espera una respuesta.
  bool get actualizando => _actualizando;

  /// Carga el estado y lo vuelve a pedir cada [intervalo] hasta [dispose].
  Future<void> iniciar() async {
    _temporizador ??= Timer.periodic(
      intervalo,
      (_) => unawaited(actualizar()),
    );
    await actualizar();
  }

  /// Pide el estado otra vez. Si ya hay una actualización en curso, no hace
  /// nada.
  Future<void> actualizar() async {
    if (_actualizando || _cerrado) return;
    _actualizando = true;
    _avisar();
    try {
      _estado = await _repositorio.obtener();
      _actualizadoEn = _reloj();
      _error = null;
    } on ErrorApi catch (fallo) {
      _error = fallo.problema;
    }
    _actualizando = false;
    _avisar();
  }

  @override
  void dispose() {
    _cerrado = true;
    _temporizador?.cancel();
    super.dispose();
  }

  void _avisar() {
    if (!_cerrado) notifyListeners();
  }
}
