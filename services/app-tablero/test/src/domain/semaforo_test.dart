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

  group('indicador donde menor es mejor (p95 <= 300 ms)', () {
    final slo = Slo(umbral: 300, margen: 30, sentido: Sentido.menorEsMejor);

    test('verde si queda bajo el umbral con holgura', () {
      expect(slo.evaluar(120), EstadoSemaforo.verde);
      expect(slo.evaluar(270), EstadoSemaforo.verde);
    });

    test('ámbar si cumple pero está dentro del margen', () {
      expect(slo.evaluar(285), EstadoSemaforo.ambar);
      expect(slo.evaluar(300), EstadoSemaforo.ambar);
    });

    test('rojo si supera el umbral', () {
      expect(slo.evaluar(301), EstadoSemaforo.rojo);
    });
  });

  group('SLO sin margen (0 errores 5xx al caer un nodo)', () {
    final slo = Slo(umbral: 0, margen: 0, sentido: Sentido.menorEsMejor);

    test('verde con 0 errores', () {
      expect(slo.evaluar(0), EstadoSemaforo.verde);
    });

    test('rojo con un solo error', () {
      expect(slo.evaluar(1), EstadoSemaforo.rojo);
    });
  });

  group('validación', () {
    const sentido = Sentido.mayorEsMejor;

    test('rechaza un margen negativo', () {
      expect(
        () => Slo(umbral: 99, margen: -1, sentido: sentido),
        throwsArgumentError,
      );
    });

    test('rechaza un umbral o un margen que no son finitos', () {
      expect(
        () => Slo(umbral: double.nan, margen: 0, sentido: sentido),
        throwsArgumentError,
      );
      expect(
        () => Slo(umbral: 99, margen: double.infinity, sentido: sentido),
        throwsArgumentError,
      );
    });

    test('rechaza un valor medido que no es finito', () {
      final slo = Slo(umbral: 99, margen: 0.5, sentido: sentido);

      expect(() => slo.evaluar(double.nan), throwsArgumentError);
      expect(() => slo.evaluar(double.infinity), throwsArgumentError);
    });
  });
}
