/// Librería del chasis para Dart y Flutter web (APP-05).
///
/// Implementa, para la app tablero, los estándares de
/// `chassis/cross-cutting/` que aplican a un cliente: cliente HTTP con
/// `traceparent` (W3C), errores *Problem Details* (RFC 9457), timeout y
/// reintentos, y logs JSON.
library;

export 'package:ated_chasis/src/cliente_http.dart';
export 'package:ated_chasis/src/log.dart';
export 'package:ated_chasis/src/problema.dart';
export 'package:ated_chasis/src/traza.dart';
