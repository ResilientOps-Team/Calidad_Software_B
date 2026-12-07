import 'package:app_tablero/src/domain/semaforo.dart';
import 'package:app_tablero/src/presentation/comunes/semaforo.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

void main() {
  test('nombreSemaforo dice el color en palabras', () {
    expect(nombreSemaforo(EstadoSemaforo.verde), 'Verde');
    expect(nombreSemaforo(EstadoSemaforo.ambar), 'Ámbar');
    expect(nombreSemaforo(EstadoSemaforo.rojo), 'Rojo');
    expect(nombreSemaforo(null), 'Sin datos');
  });

  testWidgets('IconoSemaforo usa un ícono distinto por color', (tester) async {
    final iconos = <IconData?>{};
    for (final semaforo in [...EstadoSemaforo.values, null]) {
      await tester.pumpWidget(
        MaterialApp(home: Scaffold(body: IconoSemaforo(semaforo))),
      );
      iconos.add(tester.widget<Icon>(find.byType(Icon)).icon);
    }

    expect(iconos, hasLength(4));
  });
}
