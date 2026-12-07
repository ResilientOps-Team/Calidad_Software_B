/// Trazabilidad de los escenarios BDD (APP-11): cada escenario de los
/// `.feature` de `integration_test/features/` tiene su prueba E2E con el
/// mismo título en `integration_test/<característica>_test.dart`, y no hay
/// pruebas E2E sin escenario.
library;

import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

final _escenarioGherkin =
    RegExp(r'^\s*Escenario:\s*(.+?)\s*$', multiLine: true);

final _escenarioDart = RegExp(r"escenario\(\s*'([^']+)'");

/// Títulos que encuentra [patron] en [texto].
Set<String> titulos(RegExp patron, String texto) => {
      for (final coincidencia in patron.allMatches(texto))
        coincidencia.group(1)!,
    };

void main() {
  group('titulos', () {
    test('lee los escenarios de un .feature', () {
      const feature = '''
Característica: Padrón
  Escenario: Uno
    Cuando busco
  Escenario:   Dos
''';

      expect(titulos(_escenarioGherkin, feature), {'Uno', 'Dos'});
    });

    test('lee los escenarios de una prueba, en una o varias líneas', () {
      const prueba = '''
escenario('Uno', (tablero) async {});
escenario(
  'Dos',
  (tablero) async {},
);
''';

      expect(titulos(_escenarioDart, prueba), {'Uno', 'Dos'});
    });
  });

  final caracteristicas = Directory('integration_test/features')
      .listSync()
      .whereType<File>()
      .where((archivo) => archivo.path.endsWith('.feature'))
      .toList()
        ..sort((a, b) => a.path.compareTo(b.path));

  test('hay escenarios en Gherkin', () {
    expect(caracteristicas, isNotEmpty);
  });

  for (final caracteristica in caracteristicas) {
    final nombre = caracteristica.uri.pathSegments.last.replaceFirst(
      RegExp(r'\.feature$'),
      '',
    );
    final prueba = File('integration_test/${nombre}_test.dart');

    group(nombre, () {
      test('tiene su prueba E2E', () {
        expect(prueba.existsSync(), isTrue, reason: '${prueba.path} no existe');
      });

      test('cada escenario tiene su prueba con el mismo título', () {
        final escenarios = titulos(
          _escenarioGherkin,
          caracteristica.readAsStringSync(),
        );
        final pruebas = titulos(_escenarioDart, prueba.readAsStringSync());

        expect(escenarios, isNotEmpty);
        expect(pruebas, unorderedEquals(escenarios));
      });
    });
  }
}
