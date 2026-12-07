import 'dart:convert';

import 'package:ated_chasis/src/traza.dart';

/// Escribe una línea de log ya formateada.
typedef EscribirLinea = void Function(String linea);

/// Nivel de un log, con el texto que exige el estándar de logs del chasis.
enum NivelLog {
  /// Detalle para depurar.
  debug('DEBUG'),

  /// Funcionamiento normal.
  info('INFO'),

  /// Algo inesperado que no impide seguir (un 4xx, un reintento).
  warn('WARN'),

  /// Una operación falló (un 5xx, sin conexión).
  error('ERROR');

  const NivelLog(this.etiqueta);

  /// Texto del campo `level`.
  final String etiqueta;
}

/// Quién escribe los logs: los campos `service`, `version` y `node`.
class IdentidadServicio {
  /// Crea la identidad. En la app web, [nodo] es `web`.
  const IdentidadServicio({
    required this.servicio,
    required this.version,
    this.nodo = 'web',
  });

  /// Nombre del servicio (campo `service`).
  final String servicio;

  /// Versión del servicio (campo `version`).
  final String version;

  /// Nodo o réplica donde corre (campo `node`).
  final String nodo;
}

/// Logs en una línea JSON con los 7 campos del estándar de logs del chasis.
///
/// Campos, en este orden: `timestamp` (ISO-8601 en UTC con milisegundos),
/// `level`, `service`, `version`, `node`, `trace_id` y `message`. En el
/// navegador, cada línea va a la consola.
class RegistroJson {
  /// Crea el registro. [escribir] y [reloj] se reemplazan en las pruebas.
  RegistroJson(
    this.identidad, {
    EscribirLinea? escribir,
    DateTime Function()? reloj,
    this.nivelMinimo = NivelLog.info,
  })  : _escribir = escribir ?? _escribirEnConsola,
        _reloj = reloj ?? DateTime.now;

  /// Identidad que va en cada línea.
  final IdentidadServicio identidad;

  /// Los niveles por debajo de este no se escriben.
  final NivelLog nivelMinimo;

  final EscribirLinea _escribir;
  final DateTime Function() _reloj;

  /// Escribe [mensaje] con el [nivel] dado.
  ///
  /// Sin [traceId] (por ejemplo, al arrancar la app) se usa uno nuevo. No
  /// incluir datos personales ni secretos en [mensaje].
  void log(NivelLog nivel, String mensaje, {String? traceId}) {
    if (nivel.index < nivelMinimo.index) return;
    _escribir(linea(nivel, mensaje, traceId: traceId));
  }

  /// Escribe [mensaje] con nivel `DEBUG`.
  void debug(String mensaje, {String? traceId}) =>
      log(NivelLog.debug, mensaje, traceId: traceId);

  /// Escribe [mensaje] con nivel `INFO`.
  void info(String mensaje, {String? traceId}) =>
      log(NivelLog.info, mensaje, traceId: traceId);

  /// Escribe [mensaje] con nivel `WARN`.
  void warn(String mensaje, {String? traceId}) =>
      log(NivelLog.warn, mensaje, traceId: traceId);

  /// Escribe [mensaje] con nivel `ERROR`.
  void error(String mensaje, {String? traceId}) =>
      log(NivelLog.error, mensaje, traceId: traceId);

  /// La línea JSON que escribiría [log], sin escribirla.
  String linea(NivelLog nivel, String mensaje, {String? traceId}) {
    return jsonEncode(<String, String>{
      'timestamp': formatearMomento(_reloj()),
      'level': nivel.etiqueta,
      'service': identidad.servicio,
      'version': identidad.version,
      'node': identidad.nodo,
      'trace_id': traceId ?? nuevoId(16),
      'message': mensaje,
    });
  }
}

/// [momento] en ISO-8601, UTC y con milisegundos: `2026-12-04T21:15:30.123Z`.
String formatearMomento(DateTime momento) {
  final iso = momento.toUtc().toIso8601String();
  // toIso8601String agrega los microsegundos cuando no son cero.
  return '${iso.substring(0, 23)}Z';
}

void _escribirEnConsola(String linea) {
  // En el navegador, print escribe en la consola: es la salida estándar de la
  // app web, como stdout en los servicios.
  // ignore: avoid_print
  print(linea);
}
