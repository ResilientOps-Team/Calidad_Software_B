import 'package:ejemplo_ci/saludo.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('saluda por nombre', () {
    expect(saludo('  Ana '), 'Hola, Ana');
  });

  test('sin nombre saluda genérico', () {
    expect(saludo(' '), 'Hola');
    expect(saludo(null), 'Hola');
  });
}
