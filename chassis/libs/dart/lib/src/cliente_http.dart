import 'dart:async';
import 'dart:convert';

import 'package:ated_chasis/src/log.dart';
import 'package:ated_chasis/src/problema.dart';
import 'package:ated_chasis/src/traza.dart';
import 'package:http/http.dart' as http;

/// Devuelve el JWT de la sesión, o `null` si no hay sesión.
typedef ProveedorToken = FutureOr<String?> Function();

/// Espera antes de un reintento. Las pruebas la reemplazan para no esperar.
typedef Esperar = Future<void> Function(Duration espera);

/// Métodos idempotentes (RFC 9110, sección 9.2.2): los únicos que se
/// reintentan. `POST` y `PATCH` nunca se reintentan solos.
const Set<String> metodosIdempotentes = {
  'GET',
  'HEAD',
  'OPTIONS',
  'PUT',
  'DELETE',
};

/// Códigos que se reintentan, según el estándar de tolerancia a fallos.
///
/// No se reintentan los 4xx ni el 500.
const Set<int> estadosReintentables = {502, 503, 504};

/// Respuesta correcta (código menor que 400) de la API.
class RespuestaApi {
  /// Crea la respuesta.
  const RespuestaApi({
    required this.status,
    required this.json,
    required this.traceId,
    this.cabeceras = const {},
  });

  /// Código HTTP.
  final int status;

  /// Cuerpo JSON decodificado; `null` si la respuesta no traía cuerpo.
  final Object? json;

  /// Identificador de la traza de la llamada.
  final String traceId;

  /// Cabeceras de la respuesta, con el nombre en minúsculas.
  final Map<String, String> cabeceras;

  /// El cuerpo como objeto JSON; [ErrorApi] si es otra cosa.
  Map<String, Object?> get objeto {
    final valor = json;
    if (valor is Map<String, Object?>) return valor;
    throw _cuerpoInesperado('un objeto JSON');
  }

  /// El cuerpo como lista JSON; [ErrorApi] si es otra cosa.
  List<Object?> get lista {
    final valor = json;
    if (valor is List<Object?>) return valor;
    throw _cuerpoInesperado('una lista JSON');
  }

  ErrorApi _cuerpoInesperado(String esperado) => ErrorApi(
        Problema(
          status: status,
          title: 'Respuesta inesperada',
          detail: 'El servidor no devolvió $esperado.',
          traceId: traceId,
        ),
        motivo: MotivoError.respuestaInvalida,
      );
}

/// Cliente HTTP del chasis para hablar con el gateway (APP-05).
///
/// En cada llamada:
///
/// - envía `traceparent` (W3C) y, si hay sesión, el JWT como `Bearer`;
/// - corta cada intento a los [timeout] (2 s por defecto);
/// - reintenta solo los métodos idempotentes, hasta [reintentos] veces, ante
///   un tiempo agotado, un error de conexión, 502, 503 o 504, con *backoff*
///   exponencial o el `Retry-After` del servidor;
/// - convierte todo fallo en [ErrorApi] con un [Problema] (RFC 9457);
/// - llama a `alNoAutorizado` ante un 401, para volver al inicio de sesión;
/// - escribe una línea de log JSON por llamada, con la ruta sin la consulta
///   (la consulta puede traer datos personales, como un DNI).
class ClienteAted {
  /// Crea el cliente. [base] es el origen del gateway; en la app web es
  /// `Uri.base`, porque la app y las APIs comparten origen.
  ClienteAted({
    required this.base,
    required this.registro,
    http.Client? cliente,
    ProveedorToken? token,
    this.timeout = const Duration(seconds: 2),
    this.reintentos = 3,
    this.backoff = const Duration(milliseconds: 200),
    this.esperaMaxima = const Duration(seconds: 10),
    Esperar? esperar,
    void Function()? alNoAutorizado,
  })  : _cliente = cliente ?? http.Client(),
        _token = token,
        _esperar = esperar ?? Future<void>.delayed,
        _alNoAutorizado = alNoAutorizado;

  /// URL contra la que se resuelven las rutas (`/api/v1/...`).
  final Uri base;

  /// Registro donde se escribe una línea por llamada.
  final RegistroJson registro;

  /// Tiempo límite de cada intento.
  final Duration timeout;

  /// Reintentos de una llamada idempotente, sin contar el primer intento.
  final int reintentos;

  /// Espera antes del primer reintento; se duplica en cada reintento.
  final Duration backoff;

  /// Si `Retry-After` pide esperar más que esto, no se reintenta.
  final Duration esperaMaxima;

  final http.Client _cliente;
  final ProveedorToken? _token;
  final Esperar _esperar;
  final void Function()? _alNoAutorizado;

  /// `GET` de [ruta] con los parámetros de [consulta].
  Future<RespuestaApi> get(
    String ruta, {
    Map<String, String>? consulta,
    Traza? traza,
  }) =>
      enviar('GET', ruta, consulta: consulta, traza: traza);

  /// `POST` de [cuerpo] como JSON. Nunca se reintenta.
  Future<RespuestaApi> post(String ruta, {Object? cuerpo, Traza? traza}) =>
      enviar('POST', ruta, cuerpo: cuerpo, traza: traza);

  /// `PUT` de [cuerpo] como JSON.
  Future<RespuestaApi> put(String ruta, {Object? cuerpo, Traza? traza}) =>
      enviar('PUT', ruta, cuerpo: cuerpo, traza: traza);

  /// `PATCH` de [cuerpo] como JSON. Nunca se reintenta.
  Future<RespuestaApi> patch(String ruta, {Object? cuerpo, Traza? traza}) =>
      enviar('PATCH', ruta, cuerpo: cuerpo, traza: traza);

  /// `DELETE` de [ruta].
  Future<RespuestaApi> delete(String ruta, {Traza? traza}) =>
      enviar('DELETE', ruta, traza: traza);

  /// Envía una petición con cualquier [metodo].
  ///
  /// Con [traza], la llamada continúa esa traza (por ejemplo, varias llamadas
  /// de una misma acción del usuario); sin ella, empieza una nueva.
  Future<RespuestaApi> enviar(
    String metodo,
    String ruta, {
    Map<String, String>? consulta,
    Object? cuerpo,
    Traza? traza,
  }) async {
    final verbo = metodo.toUpperCase();
    final uri = _resolver(ruta, consulta);
    final contexto = traza ?? Traza.nueva();
    final maximo = metodosIdempotentes.contains(verbo) ? reintentos : 0;
    final cronometro = Stopwatch()..start();
    final llamada = '$verbo ${uri.path}';

    for (var intento = 0;; intento++) {
      final http.Response respuesta;
      try {
        respuesta = await _intentar(verbo, uri, cuerpo, contexto.hija());
      } on ErrorApi catch (error) {
        if (intento < maximo) {
          await _reintentar(
            llamada,
            error.motivo.name,
            intento,
            maximo,
            backoff * (1 << intento),
            contexto.traceId,
          );
          continue;
        }
        registro.error(
          '$llamada ${error.motivo.name} '
          '${cronometro.elapsedMilliseconds} ms',
          traceId: contexto.traceId,
        );
        rethrow;
      }

      final status = respuesta.statusCode;
      if (intento < maximo && estadosReintentables.contains(status)) {
        final espera = _espera(respuesta.headers['retry-after'], intento);
        if (espera <= esperaMaxima) {
          await _reintentar(
            llamada,
            '$status',
            intento,
            maximo,
            espera,
            contexto.traceId,
          );
          continue;
        }
      }
      return _procesar(respuesta, llamada, contexto.traceId, cronometro);
    }
  }

  /// Cierra el cliente HTTP subyacente.
  void cerrar() => _cliente.close();

  Uri _resolver(String ruta, Map<String, String>? consulta) {
    final uri = base.resolve(ruta);
    if (consulta == null || consulta.isEmpty) return uri;
    return uri.replace(
      queryParameters: {...uri.queryParameters, ...consulta},
    );
  }

  Future<http.Response> _intentar(
    String verbo,
    Uri uri,
    Object? cuerpo,
    Traza tramo,
  ) async {
    final peticion = http.Request(verbo, uri)
      ..headers['accept'] = 'application/json, application/problem+json'
      ..headers['traceparent'] = tramo.traceparent;
    final jwt = await _token?.call();
    if (jwt != null && jwt.isNotEmpty) {
      peticion.headers['authorization'] = 'Bearer $jwt';
    }
    if (cuerpo != null) {
      peticion
        ..headers['content-type'] = 'application/json'
        ..body = jsonEncode(cuerpo);
    }
    try {
      return await _enviarYLeer(peticion).timeout(timeout);
    } on TimeoutException {
      throw ErrorApi(
        Problema(
          status: 0,
          title: 'Tiempo de espera agotado',
          detail: 'El servidor no respondió a tiempo. Inténtalo de nuevo.',
          traceId: tramo.traceId,
        ),
        motivo: MotivoError.tiempoAgotado,
      );
    } on http.ClientException {
      throw ErrorApi(
        Problema(
          status: 0,
          title: 'Sin conexión',
          detail: 'No se pudo conectar con el servidor.',
          traceId: tramo.traceId,
        ),
        motivo: MotivoError.sinConexion,
      );
    }
  }

  Future<http.Response> _enviarYLeer(http.Request peticion) async {
    final enviada = await _cliente.send(peticion);
    return await http.Response.fromStream(enviada);
  }

  Duration _espera(String? retryAfter, int intento) {
    final segundos = int.tryParse(retryAfter?.trim() ?? '');
    if (segundos != null && segundos >= 0) return Duration(seconds: segundos);
    return backoff * (1 << intento);
  }

  Future<void> _reintentar(
    String llamada,
    String motivo,
    int intento,
    int maximo,
    Duration espera,
    String traceId,
  ) {
    registro.warn(
      '$llamada $motivo: reintento ${intento + 1} de $maximo '
      'en ${espera.inMilliseconds} ms',
      traceId: traceId,
    );
    return _esperar(espera);
  }

  RespuestaApi _procesar(
    http.Response respuesta,
    String llamada,
    String traceId,
    Stopwatch cronometro,
  ) {
    final status = respuesta.statusCode;
    final linea = '$llamada $status ${cronometro.elapsedMilliseconds} ms';
    if (status >= 400) {
      registro.log(
        status >= 500 ? NivelLog.error : NivelLog.warn,
        linea,
        traceId: traceId,
      );
      if (status == 401) _alNoAutorizado?.call();
      throw ErrorApi(_problemaDe(respuesta, traceId));
    }
    registro.info(linea, traceId: traceId);
    return RespuestaApi(
      status: status,
      json: _cuerpoJson(respuesta, traceId),
      traceId: traceId,
      cabeceras: respuesta.headers,
    );
  }

  Object? _cuerpoJson(http.Response respuesta, String traceId) {
    if (respuesta.bodyBytes.isEmpty) return null;
    try {
      return jsonDecode(utf8.decode(respuesta.bodyBytes));
    } on FormatException {
      throw ErrorApi(
        Problema(
          status: respuesta.statusCode,
          title: 'Respuesta inesperada',
          detail: 'El servidor no devolvió un JSON válido.',
          traceId: traceId,
        ),
        motivo: MotivoError.respuestaInvalida,
      );
    }
  }

  Problema _problemaDe(http.Response respuesta, String traceId) {
    final status = respuesta.statusCode;
    if (esJson(respuesta.headers['content-type'])) {
      try {
        final json = jsonDecode(utf8.decode(respuesta.bodyBytes));
        if (json is Map<String, Object?>) {
          return Problema.desdeJson(json, status: status, traceId: traceId);
        }
      } on FormatException {
        // Cuerpo ilegible: se usa el problema genérico de abajo.
      }
    }
    return Problema(
      status: status,
      title: tituloDeEstado(status),
      detail: 'El servidor respondió con el código $status.',
      traceId: traceId,
    );
  }
}
