import 'dart:async';
import 'dart:convert';

import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mocktail/mocktail.dart';

const IdentidadServicio _identidad = IdentidadServicio(
  servicio: 'app-tablero',
  version: '0.1.0',
);

final RegExp _formatoTraceparent =
    RegExp(r'^00-([0-9a-f]{32})-([0-9a-f]{16})-01$');

class _ClienteHttpFalso extends Mock implements http.Client {}

http.Response _json(Object? cuerpo, {int status = 200}) => http.Response(
      jsonEncode(cuerpo),
      status,
      headers: {'content-type': 'application/json'},
    );

http.Response _problema(int status, Map<String, Object?> cuerpo) =>
    http.Response(
      jsonEncode(cuerpo),
      status,
      headers: {'content-type': 'application/problem+json'},
    );

/// Gateway simulado: responde en orden y guarda lo que recibe.
class _Prueba {
  _Prueba(this._respuestas, {this.jwt = 'token-de-prueba'});

  final List<http.Response> _respuestas;
  final String? jwt;
  final List<http.Request> peticiones = [];
  final List<Duration> esperas = [];
  final List<String> logs = [];
  int noAutorizado = 0;

  late final ClienteAted cliente = ClienteAted(
    base: Uri.parse('http://gateway.test/'),
    registro: RegistroJson(_identidad, escribir: logs.add),
    cliente: MockClient(_responder),
    token: () => jwt,
    esperar: _esperar,
    alNoAutorizado: () => noAutorizado++,
  );

  List<Map<String, Object?>> get lineas => [
        for (final linea in logs) jsonDecode(linea) as Map<String, Object?>,
      ];

  Future<http.Response> _responder(http.Request peticion) async {
    peticiones.add(peticion);
    return _respuestas.removeAt(0);
  }

  Future<void> _esperar(Duration espera) {
    esperas.add(espera);
    return Future<void>.value();
  }
}

TypeMatcher<ErrorApi> _errorApi(MotivoError motivo, int status) =>
    isA<ErrorApi>()
        .having((e) => e.motivo, 'motivo', motivo)
        .having((e) => e.problema.status, 'status', status);

void main() {
  setUpAll(() {
    registerFallbackValue(http.Request('GET', Uri.parse('http://x.test')));
  });

  group('cabeceras', () {
    test('envía traceparent W3C y el JWT como Bearer', () async {
      final prueba = _Prueba([
        _json({'ok': true}),
      ]);

      final respuesta = await prueba.cliente.get('/api/v1/indicadores');

      final peticion = prueba.peticiones.single;
      expect(peticion.method, 'GET');
      expect(peticion.url.toString(), 'http://gateway.test/api/v1/indicadores');
      final traceparent = peticion.headers['traceparent']!;
      expect(traceparent, matches(_formatoTraceparent));
      expect(peticion.headers['authorization'], 'Bearer token-de-prueba');
      expect(peticion.headers['accept'], contains('application/problem+json'));
      expect(
        respuesta.traceId,
        _formatoTraceparent.firstMatch(traceparent)!.group(1),
      );
    });

    test('sin sesión no envía Authorization', () async {
      final prueba = _Prueba([_json(null)], jwt: null);

      await prueba.cliente.get('/api/v1/indicadores');

      expect(
        prueba.peticiones.single.headers,
        isNot(contains('authorization')),
      );
    });

    test('un token vacío tampoco se envía', () async {
      final prueba = _Prueba([_json(null)], jwt: '');

      await prueba.cliente.get('/api/v1/indicadores');

      expect(
        prueba.peticiones.single.headers,
        isNot(contains('authorization')),
      );
    });

    test('cada llamada empieza una traza nueva', () async {
      final prueba = _Prueba([_json(1), _json(2)]);

      final primera = await prueba.cliente.get('/a');
      final segunda = await prueba.cliente.get('/b');

      expect(primera.traceId, isNot(segunda.traceId));
    });

    test('continúa la traza que recibe', () async {
      final prueba = _Prueba([_json(1)]);
      final traza = Traza.nueva();

      final respuesta = await prueba.cliente.get('/a', traza: traza);

      final traceparent = prueba.peticiones.single.headers['traceparent']!;
      expect(respuesta.traceId, traza.traceId);
      expect(traceparent, startsWith('00-${traza.traceId}-'));
      expect(traceparent, isNot(contains(traza.spanId)));
    });
  });

  group('respuestas correctas', () {
    test('decodifica el JSON en UTF-8', () async {
      final prueba = _Prueba([
        http.Response.bytes(
          utf8.encode('{"region":"Áncash","total":3}'),
          200,
          headers: {'content-type': 'application/json'},
        ),
      ]);

      final respuesta = await prueba.cliente.get('/api/v1/regiones/1');

      expect(respuesta.status, 200);
      expect(respuesta.objeto, {'region': 'Áncash', 'total': 3});
    });

    test('devuelve listas', () async {
      final prueba = _Prueba([
        _json([1, 2, 3]),
      ]);

      final respuesta = await prueba.cliente.get('/api/v1/lista');

      expect(respuesta.lista, [1, 2, 3]);
    });

    test('un cuerpo vacío es null', () async {
      final prueba = _Prueba([http.Response('', 204)]);

      final respuesta = await prueba.cliente.delete('/api/v1/campanas/1');

      expect(respuesta.status, 204);
      expect(respuesta.json, isNull);
    });

    test('objeto y lista fallan si el cuerpo es de otro tipo', () async {
      final prueba = _Prueba([_json('texto')]);

      final respuesta = await prueba.cliente.get('/api/v1/x');

      expect(
        () => respuesta.objeto,
        throwsA(_errorApi(MotivoError.respuestaInvalida, 200)),
      );
      expect(
        () => respuesta.lista,
        throwsA(_errorApi(MotivoError.respuestaInvalida, 200)),
      );
    });

    test('un JSON inválido es ErrorApi', () async {
      final prueba = _Prueba([http.Response('{no es json', 200)]);

      await expectLater(
        prueba.cliente.get('/api/v1/x'),
        throwsA(_errorApi(MotivoError.respuestaInvalida, 200)),
      );
    });

    test('envía el cuerpo como JSON', () async {
      final prueba = _Prueba([
        _json({'id': 7}, status: 201),
      ]);

      final respuesta = await prueba.cliente.post(
        '/api/v1/campanas',
        cuerpo: {'nombre': 'Campaña Áncash'},
      );

      final peticion = prueba.peticiones.single;
      expect(peticion.method, 'POST');
      expect(peticion.headers['content-type'], startsWith('application/json'));
      expect(jsonDecode(peticion.body), {'nombre': 'Campaña Áncash'});
      expect(respuesta.status, 201);
      expect(respuesta.cabeceras['content-type'], 'application/json');
    });

    test('put y patch envían su método', () async {
      final prueba = _Prueba([_json(1), _json(2)]);

      await prueba.cliente.put('/api/v1/a', cuerpo: {'a': 1});
      await prueba.cliente.patch('/api/v1/b', cuerpo: {'b': 2});

      expect(prueba.peticiones.map((p) => p.method), ['PUT', 'PATCH']);
    });

    test('agrega los parámetros de consulta', () async {
      final prueba = _Prueba([_json(null)]);

      await prueba.cliente.get(
        '/api/v1/ciudadanos?pagina=2',
        consulta: {'dni': '12345678'},
      );

      expect(
        prueba.peticiones.single.url.queryParameters,
        {'pagina': '2', 'dni': '12345678'},
      );
    });

    test('una consulta vacía no cambia la URL', () async {
      final prueba = _Prueba([_json(null)]);

      await prueba.cliente.get('/api/v1/a', consulta: {});

      expect(prueba.peticiones.single.url.hasQuery, isFalse);
    });

    test('el método se pasa a mayúsculas', () async {
      final prueba = _Prueba([_json(null)]);

      await prueba.cliente.enviar('head', '/api/v1/a');

      expect(prueba.peticiones.single.method, 'HEAD');
    });
  });

  group('errores RFC 9457', () {
    test('lee el problem+json con su trace_id', () async {
      final prueba = _Prueba([
        _problema(404, {
          'type': 'about:blank',
          'title': 'Not Found',
          'status': 404,
          'detail': 'La ruta no existe.',
          'trace_id': '4bf92f3577b34da6a3ce929d0e0e4736',
        }),
      ]);

      await expectLater(
        prueba.cliente.get('/api/v1/nada'),
        throwsA(
          _errorApi(MotivoError.respuesta, 404)
              .having((e) => e.problema.title, 'title', 'Not Found')
              .having((e) => e.problema.detail, 'detail', 'La ruta no existe.')
              .having(
                (e) => e.problema.traceId,
                'trace_id',
                '4bf92f3577b34da6a3ce929d0e0e4736',
              ),
        ),
      );
    });

    test('sin trace_id en el cuerpo usa el de la petición', () async {
      final prueba = _Prueba([
        _problema(422, {'title': 'Unprocessable', 'status': 422}),
      ]);

      final error = await _capturar(prueba.cliente.post('/api/v1/x'));

      final enviado = _formatoTraceparent
          .firstMatch(prueba.peticiones.single.headers['traceparent']!)!
          .group(1);
      expect(error.problema.traceId, enviado);
    });

    test('un error que no es JSON se vuelve un problema legible', () async {
      final prueba = _Prueba([
        http.Response(
          '<html>bad gateway</html>',
          500,
          headers: {'content-type': 'text/html'},
        ),
      ]);

      final error = await _capturar(prueba.cliente.get('/api/v1/x'));

      expect(error.problema.status, 500);
      expect(error.problema.title, 'Error interno del servidor');
      expect(error.problema.detail, contains('500'));
      expect(error.problema.traceId, matches(RegExp(r'^[0-9a-f]{32}$')));
    });

    test('un problem+json ilegible usa el problema genérico', () async {
      final prueba = _Prueba([
        http.Response(
          '{roto',
          400,
          headers: {'content-type': 'application/problem+json'},
        ),
      ]);

      final error = await _capturar(prueba.cliente.get('/api/v1/x'));

      expect(error.problema.title, 'Solicitud inválida');
    });

    test('un JSON que no es objeto usa el problema genérico', () async {
      final prueba = _Prueba([
        _json([1], status: 409),
      ]);

      final error = await _capturar(prueba.cliente.get('/api/v1/x'));

      expect(error.problema.title, 'Conflicto');
    });

    test('un 401 avisa para volver al inicio de sesión', () async {
      final prueba = _Prueba([
        _problema(401, {'title': 'Unauthorized', 'status': 401}),
      ]);

      final error = await _capturar(prueba.cliente.get('/api/v1/x'));

      expect(error.noAutorizado, isTrue);
      expect(prueba.noAutorizado, 1);
    });

    test('un 403 no cierra la sesión', () async {
      final prueba = _Prueba([
        _problema(403, {'title': 'Forbidden'}),
      ]);

      await _capturar(prueba.cliente.get('/api/v1/x'));

      expect(prueba.noAutorizado, 0);
    });
  });

  group('reintentos', () {
    test('un GET se reintenta ante un 503 y luego responde', () async {
      final prueba = _Prueba([
        http.Response('', 503),
        http.Response('', 502),
        _json({'ok': true}),
      ]);

      final respuesta = await prueba.cliente.get('/api/v1/x');

      expect(respuesta.status, 200);
      expect(prueba.peticiones, hasLength(3));
      expect(prueba.esperas, [
        const Duration(milliseconds: 200),
        const Duration(milliseconds: 400),
      ]);
    });

    test('se rinde tras 3 reintentos con backoff exponencial', () async {
      final prueba = _Prueba(List.generate(4, (_) => http.Response('', 504)));

      final error = await _capturar(prueba.cliente.get('/api/v1/x'));

      expect(error.problema.status, 504);
      expect(prueba.peticiones, hasLength(4));
      expect(prueba.esperas, [
        const Duration(milliseconds: 200),
        const Duration(milliseconds: 400),
        const Duration(milliseconds: 800),
      ]);
    });

    test('los reintentos comparten trace_id y cambian de tramo', () async {
      final prueba = _Prueba([http.Response('', 503), _json(null)]);

      await prueba.cliente.get('/api/v1/x');

      final cabeceras = [
        for (final p in prueba.peticiones)
          _formatoTraceparent.firstMatch(p.headers['traceparent']!)!,
      ];
      expect(cabeceras[0].group(1), cabeceras[1].group(1));
      expect(cabeceras[0].group(2), isNot(cabeceras[1].group(2)));
    });

    test('respeta Retry-After', () async {
      final prueba = _Prueba([
        http.Response('', 503, headers: {'retry-after': '3'}),
        _json(null),
      ]);

      await prueba.cliente.get('/api/v1/x');

      expect(prueba.esperas, [const Duration(seconds: 3)]);
    });

    test('un Retry-After demasiado largo no se espera', () async {
      final prueba = _Prueba([
        http.Response('', 503, headers: {'retry-after': '60'}),
      ]);

      final error = await _capturar(prueba.cliente.get('/api/v1/x'));

      expect(error.problema.status, 503);
      expect(prueba.esperas, isEmpty);
    });

    test('un Retry-After con fecha usa el backoff', () async {
      final prueba = _Prueba([
        http.Response(
          '',
          503,
          headers: {'retry-after': 'Wed, 21 Oct 2026 07:28:00 GMT'},
        ),
        _json(null),
      ]);

      await prueba.cliente.get('/api/v1/x');

      expect(prueba.esperas, [const Duration(milliseconds: 200)]);
    });

    test('no reintenta el 500 ni los 4xx', () async {
      for (final status in [500, 400, 404, 429]) {
        final prueba = _Prueba([http.Response('', status)]);

        final error = await _capturar(prueba.cliente.get('/api/v1/x'));

        expect(error.problema.status, status);
        expect(prueba.peticiones, hasLength(1));
      }
    });

    test('POST y PATCH nunca se reintentan', () async {
      final prueba = _Prueba([http.Response('', 503), http.Response('', 503)]);

      await _capturar(
        prueba.cliente.post('/api/v1/campanas', cuerpo: <String, Object?>{}),
      );
      await _capturar(prueba.cliente.patch('/api/v1/campanas/1'));

      expect(prueba.peticiones, hasLength(2));
      expect(prueba.esperas, isEmpty);
    });

    test('PUT y DELETE sí se reintentan', () async {
      final prueba = _Prueba([
        http.Response('', 503),
        _json(null),
        http.Response('', 503),
        _json(null),
      ]);

      await prueba.cliente.put('/api/v1/a', cuerpo: <String, Object?>{});
      await prueba.cliente.delete('/api/v1/a');

      expect(prueba.peticiones, hasLength(4));
    });
  });

  group('sin respuesta (mocktail)', () {
    late _ClienteHttpFalso falso;
    late List<String> logs;

    ClienteAted crear() => ClienteAted(
          base: Uri.parse('http://gateway.test/'),
          registro: RegistroJson(_identidad, escribir: logs.add),
          cliente: falso,
          timeout: const Duration(milliseconds: 20),
          esperar: (_) => Future<void>.value(),
        );

    setUp(() {
      falso = _ClienteHttpFalso();
      logs = [];
    });

    test('un GET que no responde agota 1 + 3 intentos', () async {
      when(() => falso.send(any())).thenAnswer(
        (_) => Completer<http.StreamedResponse>().future,
      );

      final error = await _capturar(crear().get('/api/v1/x'));

      expect(error.motivo, MotivoError.tiempoAgotado);
      expect(error.problema.status, 0);
      expect(error.problema.title, 'Tiempo de espera agotado');
      expect(error.problema.traceId, matches(RegExp(r'^[0-9a-f]{32}$')));
      verify(() => falso.send(any())).called(4);
    });

    test('un POST que no responde no se reintenta', () async {
      when(() => falso.send(any())).thenAnswer(
        (_) => Completer<http.StreamedResponse>().future,
      );

      final error = await _capturar(crear().post('/api/v1/campanas'));

      expect(error.motivo, MotivoError.tiempoAgotado);
      verify(() => falso.send(any())).called(1);
    });

    test('un error de conexión se reintenta y se informa', () async {
      when(() => falso.send(any())).thenThrow(http.ClientException('sin red'));

      final error = await _capturar(crear().get('/api/v1/x'));

      expect(error.motivo, MotivoError.sinConexion);
      expect(error.problema.title, 'Sin conexión');
      verify(() => falso.send(any())).called(4);
    });

    test('se recupera si la red vuelve', () async {
      var llamadas = 0;
      when(() => falso.send(any())).thenAnswer((_) async {
        llamadas++;
        if (llamadas == 1) throw http.ClientException('sin red');
        return http.StreamedResponse(
          Stream.value(utf8.encode('{"ok":true}')),
          200,
        );
      });

      final respuesta = await crear().get('/api/v1/x');

      expect(respuesta.objeto, {'ok': true});
      expect(llamadas, 2);
    });

    test('cerrar cierra el cliente HTTP', () {
      crear().cerrar();

      verify(() => falso.close()).called(1);
    });

    test('escribe los reintentos y el fallo final en el log', () async {
      when(() => falso.send(any())).thenThrow(http.ClientException('sin red'));

      await _capturar(crear().get('/api/v1/x'));

      final niveles = [
        for (final linea in logs)
          (jsonDecode(linea) as Map<String, Object?>)['level'],
      ];
      expect(niveles, ['WARN', 'WARN', 'WARN', 'ERROR']);
    });
  });

  group('logs', () {
    test('una línea por llamada, sin la consulta', () async {
      final prueba = _Prueba([_json(null)]);

      final respuesta = await prueba.cliente.get(
        '/api/v1/ciudadanos',
        consulta: {'dni': '12345678'},
      );

      final linea = prueba.lineas.single;
      expect(linea['level'], 'INFO');
      expect(linea['service'], 'app-tablero');
      expect(linea['trace_id'], respuesta.traceId);
      expect(linea['message'], startsWith('GET /api/v1/ciudadanos 200 '));
      expect(prueba.logs.single, isNot(contains('12345678')));
    });

    test('un 4xx es WARN y un 5xx es ERROR', () async {
      final prueba = _Prueba([
        http.Response('', 404),
        http.Response('', 500),
      ]);

      await _capturar(prueba.cliente.get('/api/v1/a'));
      await _capturar(prueba.cliente.get('/api/v1/b'));

      expect(prueba.lineas.map((l) => l['level']), ['WARN', 'ERROR']);
    });

    test('cada reintento deja un WARN con el mismo trace_id', () async {
      final prueba = _Prueba([http.Response('', 503), _json(null)]);

      final respuesta = await prueba.cliente.get('/api/v1/x');

      final lineas = prueba.lineas;
      expect(lineas.map((l) => l['level']), ['WARN', 'INFO']);
      expect(lineas.first['message'], contains('503: reintento 1 de 3'));
      expect(
        lineas.map((l) => l['trace_id']),
        everyElement(respuesta.traceId),
      );
    });
  });

  test('por defecto usa http.Client y espera de verdad', () async {
    final cliente = ClienteAted(
      base: Uri.parse('http://127.0.0.1:9/'),
      registro: RegistroJson(_identidad, escribir: (_) {}),
      timeout: const Duration(milliseconds: 200),
      reintentos: 1,
      backoff: const Duration(milliseconds: 1),
    );
    addTearDown(cliente.cerrar);

    await expectLater(cliente.get('/health'), throwsA(isA<ErrorApi>()));
  });
}

/// Espera a que [llamada] falle y devuelve su [ErrorApi].
Future<ErrorApi> _capturar(Future<RespuestaApi> llamada) async {
  try {
    await llamada;
  } on ErrorApi catch (error) {
    return error;
  }
  fail('La llamada debía fallar con ErrorApi.');
}
