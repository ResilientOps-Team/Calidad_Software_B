/// Búsqueda de un ciudadano del padrón por su DNI (CU-02).
library;

import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/ciudadano.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter/foundation.dart';

/// En qué punto está la búsqueda: la pantalla muestra una vista por etapa
/// (RNF-APP-09).
enum EtapaBusqueda { inicial, cargando, sinResultados, encontrado, error }

/// Busca un ciudadano por DNI y avisa a la pantalla de cada cambio.
class BusquedaPadron extends ChangeNotifier {
  BusquedaPadron(this._repositorio);

  final RepositorioPadron _repositorio;

  EtapaBusqueda _etapa = EtapaBusqueda.inicial;
  int _ultimaBusqueda = 0;
  String? _dni;
  Ciudadano? _ciudadano;
  Problema? _error;

  EtapaBusqueda get etapa => _etapa;

  /// DNI de la última búsqueda, sin espacios a los lados.
  String? get dni => _dni;

  /// El ciudadano encontrado en la etapa `encontrado`.
  Ciudadano? get ciudadano => _ciudadano;

  /// Por qué falló la búsqueda en la etapa `error`.
  Problema? get error => _error;

  /// Busca el ciudadano con [dni], que debe tener 8 dígitos.
  ///
  /// Si empieza otra búsqueda antes de que esta termine, solo se muestra el
  /// resultado de la última.
  Future<void> buscar(String dni) async {
    final busqueda = ++_ultimaBusqueda;
    _dni = dni.trim();
    _ciudadano = null;
    _error = null;
    _etapa = EtapaBusqueda.cargando;
    notifyListeners();
    try {
      final ciudadano = await _repositorio.buscarPorDni(dni.trim());
      if (busqueda != _ultimaBusqueda) return;
      _ciudadano = ciudadano;
      _etapa = ciudadano == null
          ? EtapaBusqueda.sinResultados
          : EtapaBusqueda.encontrado;
    } on ErrorApi catch (fallo) {
      if (busqueda != _ultimaBusqueda) return;
      _error = fallo.problema;
      _etapa = EtapaBusqueda.error;
    }
    notifyListeners();
  }
}
