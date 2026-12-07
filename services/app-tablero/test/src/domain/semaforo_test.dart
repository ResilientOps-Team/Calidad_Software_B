import 'package:app_tablero/src/domain/semaforo.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('indicador donde mayor es mejor (disponibilidad >= 99 %)', () {
    final slo = Slo(umbral: 99, margen: 0.5, sentido: Sentido.mayorEsMejor);

    test('verde si supera el umbral con holgura', () {
      expect(slo.evaluar(99.9), EstadoSemaforo.verde);
      expect(slo.evaluar(99.5), EstadoSemaforo.verde);
    });

    test('ámbar si cumple pero está dentro del margen', () {
      expect(slo.evaluar(99.2), EstadoSemaforo.ambar);
      expect(slo.evaluar(99), EstadoSemaforo.ambar);
    });

    test('rojo si no cumple el umbral', () {
      expect(slo.evaluar(98.7), EstadoSemaforo.rojo);
    });
  });
}
