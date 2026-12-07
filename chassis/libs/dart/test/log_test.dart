import 'dart:async';
import 'dart:convert';

import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';

const IdentidadServicio _identidad = IdentidadServicio(
  servicio: 'app-tablero',
  version: '0.1.0',
);

const String _traceId = '4bf92f3577b34da6a3ce929d0e0e4736';

Map<String, Object?> _leer(String linea) =>
    jsonDecode(linea) as Map<String, Object?>;

void main() {
  late List<String> lineas;
  late RegistroJson registro;

  setUp(() {
    lineas = [];
    registro = RegistroJson(
      _identidad,
      escribir: lineas.add,
      reloj: () => DateTime.utc(2026, 12, 4, 21, 15, 30, 123, 456),
    );
  });

  test('escribe una línea JSON con los 7 campos en orden', () {
    registro.info('tablero cargado', traceId: _traceId);

    expect(lineas, hasLength(1));
    final campos = _leer(lineas.single);
    expect(campos.keys, [
      'timestamp',
      'level',
      'service',
      'version',
      'node',
      'trace_id',
      'message',
    ]);
    expect(campos, {
      'timestamp': '2026-12-04T21:15:30.123Z',
      'level': 'INFO',
      'service': 'app-tablero',
      'version': '0.1.0',
      'node': 'web',
      'trace_id': _traceId,
      'message': 'tablero cargado',
    });
  });

  test('usa el texto de nivel del estándar', () {
    registro
      ..warn('w')
      ..error('e')
      ..log(NivelLog.info, 'i');

    expect(lineas.map((l) => _leer(l)['level']), ['WARN', 'ERROR', 'INFO']);
  });

  test('no escribe los niveles por debajo del mínimo', () {
    registro.debug('oculto');

    expect(lineas, isEmpty);
  });

  test('escribe DEBUG si el mínimo es DEBUG', () {
    RegistroJson(
      _identidad,
      escribir: lineas.add,
      nivelMinimo: NivelLog.debug,
    ).debug('visible');

    expect(_leer(lineas.single)['level'], 'DEBUG');
  });

  test('sin trace_id genera uno de 32 hexadecimales', () {
    registro.info('arranque');

    expect(
      _leer(lineas.single)['trace_id'],
      matches(RegExp(r'^[0-9a-f]{32}$')),
    );
  });

  test('un mensaje con saltos de línea sigue en una sola línea', () {
    registro.info('uno\ndos "tres"');

    expect(lineas.single, isNot(contains('\n')));
    expect(_leer(lineas.single)['message'], 'uno\ndos "tres"');
  });

  test('el nodo se puede cambiar', () {
    const identidad = IdentidadServicio(
      servicio: 's',
      version: '1',
      nodo: 'centro',
    );

    final linea = RegistroJson(identidad).linea(NivelLog.info, 'm');

    expect(_leer(linea)['node'], 'centro');
  });

  group('formatearMomento', () {
    test('pasa a UTC con milisegundos', () {
      final local = DateTime.utc(2026, 1, 2, 3, 4, 5, 6).toLocal();

      expect(formatearMomento(local), '2026-01-02T03:04:05.006Z');
    });

    test('sin milisegundos escribe .000', () {
      expect(
        formatearMomento(DateTime.utc(2026, 12, 4)),
        '2026-12-04T00:00:00.000Z',
      );
    });
  });

  test('por defecto escribe con print y usa el reloj real', () {
    final impresas = <String>[];

    _capturarPrint(
      () => RegistroJson(_identidad).info('a consola'),
      impresas.add,
    );

    final campos = _leer(impresas.single);
    expect(campos['message'], 'a consola');
    expect(
      campos['timestamp'],
      matches(RegExp(r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$')),
    );
  });
}

/// Ejecuta [cuerpo] capturando lo que escribe `print`.
void _capturarPrint(void Function() cuerpo, void Function(String) imprimir) {
  runZoned(
    cuerpo,
    zoneSpecification: ZoneSpecification(
      print: (_, __, ___, linea) => imprimir(linea),
    ),
  );
}
