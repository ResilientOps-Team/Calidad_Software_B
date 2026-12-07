import 'dart:math';

import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';

const String _traceId = '4bf92f3577b34da6a3ce929d0e0e4736';
const String _parentId = '00f067aa0ba902b7';
const String _valida = '00-$_traceId-$_parentId-01';

final RegExp _formato = RegExp(r'^00-[0-9a-f]{32}-[0-9a-f]{16}-0[01]$');

/// Devuelve ceros en las primeras [ceros] llamadas y después 171 (`ab`).
class _AleatorioConCeros implements Random {
  _AleatorioConCeros(this.ceros);

  final int ceros;
  int llamadas = 0;

  @override
  int nextInt(int max) => llamadas++ < ceros ? 0 : 171;

  @override
  bool nextBool() => false;

  @override
  double nextDouble() => 0;
}

void main() {
  group('leerTraceparent', () {
    test('lee una cabecera válida', () {
      final traza = leerTraceparent(_valida);

      expect(traza, isNotNull);
      expect(traza!.traceId, _traceId);
      expect(traza.spanId, _parentId);
      expect(traza.muestreada, isTrue);
      expect(traza.traceparent, _valida);
    });

    test('lee el indicador de muestreo apagado', () {
      final traza = leerTraceparent('00-$_traceId-$_parentId-00');

      expect(traza!.muestreada, isFalse);
      expect(traza.traceparent, endsWith('-00'));
    });

    test('ignora espacios alrededor', () {
      expect(leerTraceparent('  $_valida \t')?.traceId, _traceId);
    });

    test('acepta una versión superior con campos extra', () {
      final traza = leerTraceparent('01-$_traceId-$_parentId-01-extra');

      expect(traza?.traceId, _traceId);
    });

    final invalidas = <String, String?>{
      'nula': null,
      'vacía': '',
      'corta': '00-$_traceId-$_parentId-0',
      'versión 00 con extra': '$_valida-extra',
      'versión ff': 'ff-$_traceId-$_parentId-01',
      'versión no hexadecimal': 'zz-$_traceId-$_parentId-01',
      'extra sin guion': '01-$_traceId-$_parentId-01x',
      'separador incorrecto': '00_${_traceId}_${_parentId}_01',
      'mayúsculas': '00-${_traceId.toUpperCase()}-$_parentId-01',
      'trace-id de ceros': '00-${'0' * 32}-$_parentId-01',
      'parent-id de ceros': '00-$_traceId-${'0' * 16}-01',
      'flags no hexadecimales': '00-$_traceId-$_parentId-0g',
    };
    for (final MapEntry(key: caso, value: cabecera) in invalidas.entries) {
      test('ignora una cabecera inválida: $caso', () {
        expect(leerTraceparent(cabecera), isNull);
      });
    }
  });

  group('Traza', () {
    test('nueva genera identificadores con el formato W3C', () {
      final traza = Traza.nueva();

      expect(traza.traceparent, matches(_formato));
      expect(traza.muestreada, isTrue);
    });

    test('dos trazas nuevas son distintas', () {
      expect(Traza.nueva().traceId, isNot(Traza.nueva().traceId));
    });

    test('hija conserva el trace-id y cambia el tramo', () {
      final padre = leerTraceparent('00-$_traceId-$_parentId-00')!;
      final hija = padre.hija();

      expect(hija.traceId, _traceId);
      expect(hija.spanId, isNot(_parentId));
      expect(hija.muestreada, isFalse);
      expect(hija.traceparent, matches(_formato));
    });

    test('toString muestra la cabecera', () {
      expect(leerTraceparent(_valida).toString(), 'Traza($_valida)');
    });
  });

  group('nuevoId', () {
    test('tiene el doble de caracteres que de bytes', () {
      expect(nuevoId(16), matches(RegExp(r'^[0-9a-f]{32}$')));
      expect(nuevoId(8), matches(RegExp(r'^[0-9a-f]{16}$')));
    });

    test('nunca devuelve solo ceros', () {
      final aleatorio = _AleatorioConCeros(8);

      expect(nuevoId(8, aleatorio: aleatorio), 'ab' * 8);
      expect(aleatorio.llamadas, 16);
    });

    test('Traza.nueva usa el generador que recibe', () {
      final traza = Traza.nueva(aleatorio: _AleatorioConCeros(0));

      expect(traza.traceId, 'ab' * 16);
      expect(traza.spanId, 'ab' * 8);
    });
  });
}
