import 'package:app_tablero/src/domain/campana.dart';
import 'package:flutter_test/flutter_test.dart';

Campana _campana({
  EstadoCampana estado = EstadoCampana.enviando,
  int total = 200,
  int enviados = 0,
  int fallidos = 0,
}) {
  return Campana(
    id: 'c-1',
    nombre: 'Fresas para Japón',
    estado: estado,
    total: total,
    enviados: enviados,
    fallidos: fallidos,
    mensajesPorSegundo: 1000,
  );
}

void main() {
  group('avance', () {
    test('cuenta los enviados y los fallidos', () {
      final campana = _campana(enviados: 90, fallidos: 10);

      expect(campana.procesados, 100);
      expect(campana.pendientes, 100);
      expect(campana.avance, 0.5);
    });

    test('empieza en 0', () {
      expect(_campana().avance, 0);
      expect(_campana().pendientes, 200);
    });

    test('nunca pasa de 1 ni deja pendientes negativos', () {
      final campana = _campana(total: 10, enviados: 12);

      expect(campana.avance, 1);
      expect(campana.pendientes, 0);
    });

    test('una campaña sin destinatarios está al 100 %', () {
      expect(_campana(total: 0).avance, 1);
    });
  });

  group('terminada', () {
    test('solo completada y fallida son estados finales (C-11)', () {
      final finales = [
        for (final estado in EstadoCampana.values)
          if (_campana(estado: estado).terminada) estado,
      ];

      expect(finales, [EstadoCampana.completada, EstadoCampana.fallida]);
    });
  });

  test('la traza es opcional', () {
    expect(_campana().traceId, isNull);
  });

  test('una campaña nueva guarda sus criterios de segmentación', () {
    const nueva = NuevaCampana(
      nombre: 'Fresas para Japón',
      plantilla: 'Su lote fue seleccionado.',
      criterios: CriteriosSegmentacion(
        cultivo: 'fresa',
        regiones: ['LA LIBERTAD', 'AREQUIPA'],
      ),
    );

    expect(nueva.criterios.cultivo, 'fresa');
    expect(nueva.criterios.regiones, hasLength(2));
  });
}
