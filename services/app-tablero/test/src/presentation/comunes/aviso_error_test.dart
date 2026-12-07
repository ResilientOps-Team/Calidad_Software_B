import 'package:app_tablero/src/presentation/comunes/aviso_error.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

const _problema = Problema(
  status: 503,
  title: 'Servicio no disponible',
  detail: 'El padrón no responde.',
  traceId: '4bf92f3577b34da6a3ce929d0e0e4736',
);

void main() {
  Future<void> mostrar(WidgetTester tester, AvisoError aviso) {
    return tester.pumpWidget(MaterialApp(home: Scaffold(body: aviso)));
  }

  testWidgets('muestra el problema con su traza', (tester) async {
    await mostrar(tester, const AvisoError(problema: _problema));

    expect(find.text('Servicio no disponible'), findsOneWidget);
    expect(find.text('El padrón no responde.'), findsOneWidget);
    expect(
      find.text('Traza: 4bf92f3577b34da6a3ce929d0e0e4736'),
      findsOneWidget,
    );
  });

  testWidgets('sin alReintentar no muestra el botón', (tester) async {
    await mostrar(tester, const AvisoError(problema: _problema));

    expect(find.widgetWithText(FilledButton, 'Reintentar'), findsNothing);
  });

  testWidgets('Reintentar llama a alReintentar', (tester) async {
    var reintentos = 0;
    await mostrar(
      tester,
      AvisoError(problema: _problema, alReintentar: () => reintentos++),
    );

    await tester.tap(find.widgetWithText(FilledButton, 'Reintentar'));

    expect(reintentos, 1);
  });
}
