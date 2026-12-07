import 'dart:convert';

import 'package:app_tablero/src/api/lector_json.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';

/// Como llega de la API: decodificado con `jsonDecode`.
LectorJson _lector(Map<String, Object?> json) =>
    LectorJson.de(jsonDecode(jsonEncode(json)));

Matcher _formato(String mensaje) => throwsA(
      isA<FormatException>().having((e) => e.message, 'message', mensaje),
    );

void main() {
  final lector = _lector({
    'texto': 'hola',
    'nulo': null,
    'entero': 7,
    'decimal': 2.5,
    'fecha': '2026-11-01',
    'fecha_hora': '2026-12-04T21:15:30Z',
    'mal_fecha': 'ayer',
    'lista': ['a', 'b'],
    'mezcla': ['a', 1],
    'objetos': [
      {'x': 1},
      {'x': 2},
    ],
    'objeto': {
      'textos': {'a': 'b'},
      'enteros': {'a': 1},
      'numeros': {'a': 1, 'b': 0.5},
    },
  });

  group('campos obligatorios', () {
    test('lee cada tipo', () {
      expect(lector.texto('texto'), 'hola');
      expect(lector.entero('entero'), 7);
      expect(lector.numero('decimal'), 2.5);
      expect(lector.numero('entero'), 7);
      expect(lector.fecha('fecha'), DateTime(2026, 11));
      expect(lector.fecha('fecha_hora'), DateTime.utc(2026, 12, 4, 21, 15, 30));
      expect(lector.textos('lista'), ['a', 'b']);
      expect(lector.lista('mezcla'), ['a', 1]);
      expect(lector.objetos('objetos').map((o) => o.entero('x')), [1, 2]);
    });

    test('un campo que falta dice cuál es', () {
      expect(() => lector.texto('no_existe'), _formato(r'Falta $.no_existe.'));
      expect(() => lector.texto('nulo'), _formato(r'Falta $.nulo.'));
    });

    test('un campo de otro tipo dice cuál es', () {
      expect(
        () => lector.entero('texto'),
        _formato(r'$.texto no es del tipo esperado.'),
      );
      expect(
        () => lector.textos('mezcla'),
        _formato(r'$.mezcla[1] no es del tipo esperado.'),
      );
    });

    test('una fecha inválida dice cuál es', () {
      expect(
        () => lector.fecha('mal_fecha'),
        _formato(r'$.mal_fecha no es una fecha: ayer.'),
      );
    });
  });

  group('campos opcionales', () {
    test('null o ausente es null', () {
      expect(lector.textoOpcional('nulo'), isNull);
      expect(lector.textoOpcional('no_existe'), isNull);
      expect(lector.fechaOpcional('nulo'), isNull);
    });

    test('con valor se leen igual que los obligatorios', () {
      expect(lector.textoOpcional('texto'), 'hola');
      expect(lector.fechaOpcional('fecha'), DateTime(2026, 11));
    });

    test('con otro tipo fallan', () {
      expect(
        () => lector.textoOpcional('entero'),
        _formato(r'$.entero no es del tipo esperado.'),
      );
    });
  });

  group('objetos y mapas', () {
    final objeto = lector.objeto('objeto');

    test('el objeto anidado conserva su ruta', () {
      expect(objeto.ruta, r'$.objeto');
      expect(
        () => objeto.texto('falta'),
        _formato(r'Falta $.objeto.falta.'),
      );
    });

    test('lee mapas de textos, enteros y números', () {
      expect(objeto.textosPorClave('textos'), {'a': 'b'});
      expect(objeto.enterosPorClave('enteros'), {'a': 1});
      expect(objeto.numerosPorClave('numeros'), {'a': 1, 'b': 0.5});
    });

    test('un valor de otro tipo en un mapa dice su clave', () {
      expect(
        () => objeto.enterosPorClave('numeros'),
        _formato(r'$.objeto.numeros.b no es del tipo esperado.'),
      );
    });

    test('un elemento que no es objeto dice su posición', () {
      expect(
        () => lector.objetos('lista'),
        _formato(r'$.lista[0] no es un objeto JSON.'),
      );
    });

    test('la raíz debe ser un objeto', () {
      expect(
        () => LectorJson.de(<Object?>[]),
        _formato(r'$ no es un objeto JSON.'),
      );
    });
  });

  group('leerRespuesta', () {
    const traceId = '4bf92f3577b34da6a3ce929d0e0e4736';

    test('devuelve lo que lee', () {
      const respuesta = RespuestaApi(
        status: 200,
        json: {'x': 'y'},
        traceId: traceId,
      );

      expect(leerRespuesta(respuesta, (json) => json.texto('x')), 'y');
    });

    test('un cuerpo que no cumple el contrato es ErrorApi con trace_id', () {
      const respuesta = RespuestaApi(
        status: 200,
        json: <Object?>[],
        traceId: traceId,
      );

      expect(
        () => leerRespuesta(respuesta, (json) => json.texto('x')),
        throwsA(
          isA<ErrorApi>()
              .having((e) => e.motivo, 'motivo', MotivoError.respuestaInvalida)
              .having((e) => e.problema.status, 'status', 200)
              .having((e) => e.problema.traceId, 'trace_id', traceId)
              .having(
                (e) => e.problema.detail,
                'detail',
                r'$ no es un objeto JSON.',
              ),
        ),
      );
    });
  });

  test('fechaIso escribe AAAA-MM-DD con ceros a la izquierda', () {
    expect(fechaIso(DateTime(2026, 3, 5)), '2026-03-05');
    expect(fechaIso(DateTime(2026, 12, 31, 23, 59)), '2026-12-31');
  });
}
