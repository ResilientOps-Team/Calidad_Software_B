import 'package:app_tablero/src/application/formulario_campana.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('separarRegiones', () {
    test('separa por comas, sin espacios y en mayúsculas', () {
      expect(
        separarRegiones(' la libertad, Arequipa ,PUNO'),
        ['LA LIBERTAD', 'AREQUIPA', 'PUNO'],
      );
    });

    test('ignora los tramos vacíos', () {
      expect(separarRegiones('cusco, , ,'), ['CUSCO']);
    });

    test('sin regiones devuelve una lista vacía', () {
      expect(separarRegiones(''), isEmpty);
      expect(separarRegiones(' , '), isEmpty);
    });
  });

  test('armarCampana quita los espacios y separa las regiones', () {
    final campana = armarCampana(
      nombre: '  Fresas para Japón ',
      plantilla: ' Su lote fue seleccionado. ',
      cultivo: ' fresa ',
      regiones: 'la libertad, arequipa',
    );

    expect(campana.nombre, 'Fresas para Japón');
    expect(campana.plantilla, 'Su lote fue seleccionado.');
    expect(campana.criterios.cultivo, 'fresa');
    expect(campana.criterios.regiones, ['LA LIBERTAD', 'AREQUIPA']);
  });
}
