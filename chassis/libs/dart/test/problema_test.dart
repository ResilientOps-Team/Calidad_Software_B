import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';

const String _traceId = '4bf92f3577b34da6a3ce929d0e0e4736';
const String _otroTraceId = '0af7651916cd43dd8448eb211c80319c';

void main() {
  group('Problema.desdeJson', () {
    test('lee los cinco campos del estándar', () {
      final problema = Problema.desdeJson(
        {
          'type': 'https://ated.pe/problemas/no-encontrado',
          'title': 'Not Found',
          'status': 404,
          'detail': 'La ruta no existe.',
          'trace_id': _traceId,
        },
        status: 404,
        traceId: _otroTraceId,
      );

      expect(problema.type, 'https://ated.pe/problemas/no-encontrado');
      expect(problema.title, 'Not Found');
      expect(problema.status, 404);
      expect(problema.detail, 'La ruta no existe.');
      expect(problema.traceId, _traceId);
    });

    test('completa los campos que faltan', () {
      final problema = Problema.desdeJson(
        const {},
        status: 503,
        traceId: _otroTraceId,
      );

      expect(problema.type, 'about:blank');
      expect(problema.title, 'Servicio no disponible');
      expect(problema.detail, isEmpty);
      expect(problema.traceId, _otroTraceId);
    });

    test('ignora campos vacíos o que no son texto', () {
      final problema = Problema.desdeJson(
        {'title': '  ', 'detail': 42, 'trace_id': null, 'type': false},
        status: 404,
      );

      expect(problema.title, 'No encontrado');
      expect(problema.detail, isEmpty);
      expect(problema.type, 'about:blank');
      expect(problema.traceId, isEmpty);
    });

    test('el status es siempre el de la respuesta', () {
      final problema = Problema.desdeJson({'status': 200}, status: 500);

      expect(problema.status, 500);
    });
  });

  test('toString incluye el código, el título y el trace_id', () {
    const problema = Problema(status: 404, title: 'X', traceId: _traceId);

    expect(problema.toString(), 'Problema(404 X, trace_id: $_traceId)');
  });

  group('ErrorApi', () {
    test('un 401 de respuesta es no autorizado', () {
      const error = ErrorApi(Problema(status: 401, title: 'Unauthorized'));

      expect(error.noAutorizado, isTrue);
      expect(error.motivo, MotivoError.respuesta);
    });

    test('otros códigos o motivos no son no autorizado', () {
      const otroCodigo = ErrorApi(Problema(status: 403, title: 'Forbidden'));
      const sinRespuesta = ErrorApi(
        Problema(status: 401, title: 't'),
        motivo: MotivoError.sinConexion,
      );

      expect(otroCodigo.noAutorizado, isFalse);
      expect(sinRespuesta.noAutorizado, isFalse);
    });

    test('toString incluye el motivo y el problema', () {
      const error = ErrorApi(
        Problema(status: 0, title: 'Sin conexión'),
        motivo: MotivoError.sinConexion,
      );

      expect(
        error.toString(),
        'ErrorApi(sinConexion): Problema(0 Sin conexión, trace_id: )',
      );
    });
  });

  group('esJson', () {
    final casos = <String?, bool>{
      'application/json': true,
      'application/json; charset=utf-8': true,
      'application/problem+json': true,
      'Application/Problem+JSON; charset=utf-8': true,
      'text/plain': false,
      'text/html; charset=utf-8': false,
      'application/jsonx': false,
      '': false,
      null: false,
    };
    for (final MapEntry(key: tipo, value: esperado) in casos.entries) {
      test('$tipo → $esperado', () {
        expect(esJson(tipo), esperado);
      });
    }
  });

  group('tituloDeEstado', () {
    test('tiene un título para cada código común', () {
      for (final status in [400, 401, 403, 404, 409, 422, 429]) {
        expect(tituloDeEstado(status), isNot(startsWith('Error HTTP')));
      }
      for (final status in [500, 502, 503, 504]) {
        expect(tituloDeEstado(status), isNot(startsWith('Error HTTP')));
      }
    });

    test('usa uno genérico para los demás', () {
      expect(tituloDeEstado(418), 'Error HTTP 418');
    });
  });
}
