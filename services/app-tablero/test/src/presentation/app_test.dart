import 'package:app_tablero/src/presentation/app.dart';
import 'package:app_tablero/src/presentation/navegacion/modulos.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_inicio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

void main() {
  testWidgets('usa el título de ATED-Perú', (tester) async {
    await tester.pumpWidget(const AppTablero());

    final app = tester.widget<MaterialApp>(find.byType(MaterialApp));
    expect(app.title, AppTablero.titulo);
  });

  testWidgets('abre en la pantalla de inicio', (tester) async {
    await tester.pumpWidget(const AppTablero());

    expect(find.byType(PantallaInicio), findsOneWidget);
    expect(find.text('Tablero de control'), findsOneWidget);
  });

  testWidgets('muestra un módulo por pantalla planificada', (tester) async {
    await tester.pumpWidget(const AppTablero());

    for (final modulo in modulosTablero) {
      expect(find.text(modulo.titulo), findsOneWidget);
      expect(find.text(modulo.casoDeUso), findsOneWidget);
    }
  });
}
