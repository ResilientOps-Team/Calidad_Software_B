/// Carga de datos de solo lectura que una pantalla pide al abrirse.
library;

import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter/foundation.dart';

/// En qué punto está la carga: la pantalla muestra una vista por etapa
/// (RNF-APP-09).
enum EtapaCarga { cargando, datos, error }

/// Pide los datos con la función que recibe y avisa de cada cambio.
///
/// Sirve para cualquier consulta sin parámetros, como el reporte de calidad
/// de datos del padrón.
class Carga<T extends Object> extends ChangeNotifier {
  Carga(this._obtener);

  final Future<T> Function() _obtener;

  EtapaCarga _etapa = EtapaCarga.cargando;
  int _ultimaCarga = 0;
  T? _datos;
  Problema? _error;

  EtapaCarga get etapa => _etapa;

  /// Los datos de la última carga correcta, en la etapa `datos`.
  T? get datos => _datos;

  /// Por qué falló la carga, en la etapa `error`.
  Problema? get error => _error;

  /// Pide los datos otra vez. Si empieza otra carga antes de que esta
  /// termine, solo cuenta la última.
  Future<void> cargar() async {
    final carga = ++_ultimaCarga;
    _etapa = EtapaCarga.cargando;
    _error = null;
    notifyListeners();
    try {
      final datos = await _obtener();
      if (carga != _ultimaCarga) return;
      _datos = datos;
      _etapa = EtapaCarga.datos;
    } on ErrorApi catch (fallo) {
      if (carga != _ultimaCarga) return;
      _datos = null;
      _error = fallo.problema;
      _etapa = EtapaCarga.error;
    }
    notifyListeners();
  }
}
