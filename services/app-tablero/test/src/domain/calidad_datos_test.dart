import 'package:app_tablero/src/domain/calidad_datos.dart';
import 'package:flutter_test/flutter_test.dart';

ReporteCalidadDatos _reporte({
  int registrosImportados = 1000,
  int duplicados = 250,
  Map<String, int> inconsistenciasPorTipo = const {},
  Map<String, double> completitudPorCampo = const {},
}) {
  return ReporteCalidadDatos(
    generadoEn: DateTime.utc(2026, 12, 7),
    registrosImportados: registrosImportados,
    ciudadanosUnicos: registrosImportados - duplicados,
    duplicados: duplicados,
    inconsistencias: 12,
    completitud: 87.5,
    importacionesPendientes: 0,
    inconsistenciasPorTipo: inconsistenciasPorTipo,
    completitudPorCampo: completitudPorCampo,
  );
}

void main() {
  group('porcentajeDuplicados', () {
    test('es la parte de los registros importados que se fusionó', () {
      expect(_reporte().porcentajeDuplicados, 25);
    });

    test('es 0 si no hay registros importados', () {
      final reporte = _reporte(registrosImportados: 0, duplicados: 0);

      expect(reporte.porcentajeDuplicados, 0);
    });
  });

  test('inconsistencias de mayor a menor y, si empatan, por nombre', () {
    final reporte = _reporte(
      inconsistenciasPorTipo: {
        'nombre_distinto': 3,
        'fecha_invalida': 7,
        'dni_invalido': 3,
      },
    );

    expect(
      reporte.inconsistenciasOrdenadas.map((e) => e.key),
      ['fecha_invalida', 'dni_invalido', 'nombre_distinto'],
    );
  });

  test('campos de menor a mayor completitud y, si empatan, por nombre', () {
    final reporte = _reporte(
      completitudPorCampo: {
        'ubigeo': 40.5,
        'dni': 99,
        'fecha_nacimiento': 40.5,
      },
    );

    expect(
      reporte.camposMenosCompletos.map((e) => e.key),
      ['fecha_nacimiento', 'ubigeo', 'dni'],
    );
  });

  test('sin datos por tipo, campo ni fuente las listas están vacías', () {
    final reporte = _reporte();

    expect(reporte.inconsistenciasOrdenadas, isEmpty);
    expect(reporte.camposMenosCompletos, isEmpty);
    expect(reporte.porFuente, isEmpty);
  });

  test('la calidad por fuente guarda sus tres valores', () {
    const fuente = CalidadPorFuente(
      fuente: 'MINSA',
      registros: 300,
      completitud: 91.2,
    );

    expect(fuente.fuente, 'MINSA');
    expect(fuente.registros, 300);
    expect(fuente.completitud, 91.2);
  });
}
