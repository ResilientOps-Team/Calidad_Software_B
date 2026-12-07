/// Datos que se actualizan solos mientras una pantalla está abierta: el
/// estado de la plataforma (APP-09) y el panel de SLOs (APP-19).
library;

import 'dart:async';

import 'package:app_tablero/src/application/carga.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter/foundation.dart';

/// Pide los datos con la función que recibe y los vuelve a pedir cada
/// [intervalo], para ver en vivo, por ejemplo, la caída de un nodo de la
/// base de datos.
///
/// Una actualización no borra los últimos datos: si falla, la pantalla los
/// sigue mostrando junto con el error.
class MonitorEnVivo<T extends Object> extends ChangeNotifier {
  /// [reloj] da la hora actual; las pruebas lo reemplazan.
  MonitorEnVivo(
    this._obtener, {
    this.intervalo = const Duration(seconds: 15),
    DateTime Function()? reloj,
  }) : _reloj = reloj ?? DateTime.now;

  final Future<T> Function() _obtener;
  final DateTime Function() _reloj;

  /// Tiempo entre dos actualizaciones: el intervalo con que Prometheus
  /// consulta a cada servicio.
  final Duration intervalo;

  Timer? _temporizador;
  bool _cerrado = false;
  bool _actualizando = false;
  T? _datos;
  DateTime? _actualizadoEn;
  Problema? _error;

  /// `cargando` hasta los primeros datos, `error` si no se pudo obtener
  /// ninguno y `datos` desde que hay alguno.
  EtapaCarga get etapa {
    if (_datos != null) return EtapaCarga.datos;
    if (_actualizando || _error == null) return EtapaCarga.cargando;
    return EtapaCarga.error;
  }

  /// Los últimos datos obtenidos.
  T? get datos => _datos;

  /// Cuándo se obtuvieron los últimos datos.
  DateTime? get actualizadoEn => _actualizadoEn;

  /// Por qué falló la última actualización; `null` si salió bien.
  Problema? get error => _error;

  /// `true` mientras se espera una respuesta.
  bool get actualizando => _actualizando;

  /// Carga los datos y los vuelve a pedir cada [intervalo] hasta [dispose].
  Future<void> iniciar() async {
    _temporizador ??= Timer.periodic(
      intervalo,
      (_) => unawaited(actualizar()),
    );
    await actualizar();
  }

  /// Pide los datos otra vez. Si ya hay una actualización en curso, no hace
  /// nada.
  Future<void> actualizar() async {
    if (_actualizando || _cerrado) return;
    _actualizando = true;
    _avisar();
    try {
      _datos = await _obtener();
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
