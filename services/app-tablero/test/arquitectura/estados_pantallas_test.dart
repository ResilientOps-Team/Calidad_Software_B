import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

/// Estados que cada pantalla prueba con un widget test (APP-07): un
/// `testWidgets` cuyo nombre empieza con `<estado>: `.
///
/// - `cargando`: espera la respuesta del gateway.
/// - `vacío`: no hay nada que mostrar todavía (formulario sin enviar, sin
///   resultados, sin sesión).
/// - `error`: el gateway respondió un problema RFC 9457.
/// - `datos`: muestra la respuesta.
///
/// La pantalla de inicio no llama al gateway: no tiene `cargando` ni
/// `error`. Una pantalla nueva tiene que agregarse aquí.
const estadosPorPantalla = <String, Set<String>>{
  'pantalla_calidad_datos': {'cargando', 'vacío', 'error', 'datos'},
  'pantalla_campanas': {'cargando', 'vacío', 'error', 'datos'},
  'pantalla_indicadores': {'cargando', 'vacío', 'error', 'datos'},
  'pantalla_inicio': {'vacío', 'datos'},
  'pantalla_inicio_sesion': {'cargando', 'vacío', 'error', 'datos'},
  'pantalla_padron': {'cargando', 'vacío', 'error', 'datos'},
  'pantalla_plataforma': {'cargando', 'vacío', 'error', 'datos'},
  'pantalla_slos': {'cargando', 'vacío', 'error', 'datos'},
};

final _pruebaDeEstado = RegExp(
  r"testWidgets\(\s*'(cargando|vacío|error|datos): ",
);

/// Estados que prueban los `testWidgets` de [codigo].
Set<String> estadosProbados(String codigo) => {
      for (final prueba in _pruebaDeEstado.allMatches(codigo)) prueba.group(1)!,
    };

void main() {
  test('estadosProbados lee el estado del nombre de cada prueba', () {
    const codigo = '''
testWidgets('cargando: muestra el progreso', (tester) async {});
testWidgets(
  'error: muestra el problema',
  (tester) async {},
);
testWidgets('cumple las guías de accesibilidad', (tester) async {});
''';

    expect(estadosProbados(codigo), {'cargando', 'error'});
  });

  final pantallas = Directory('lib/src/presentation/pantallas')
      .listSync()
      .whereType<File>()
      .map((archivo) => archivo.uri.pathSegments.last)
      .where((nombre) => nombre.endsWith('.dart'))
      .map((nombre) => nombre.substring(0, nombre.length - '.dart'.length))
      .toList()
    ..sort();

  test('cada pantalla declara los estados que prueba', () {
    expect(pantallas, unorderedEquals(estadosPorPantalla.keys));
  });

  for (final pantalla in pantallas) {
    test('$pantalla prueba sus estados', () {
      final prueba =
          File('test/src/presentation/pantallas/${pantalla}_test.dart');
      expect(prueba.existsSync(), isTrue, reason: '${prueba.path} no existe');

      final probados = estadosProbados(prueba.readAsStringSync());
      final exigidos = estadosPorPantalla[pantalla] ?? const <String>{};
      expect(
        exigidos.difference(probados),
        isEmpty,
        reason: 'Faltan widget tests de estos estados en ${prueba.path}',
      );
    });
  }
}
