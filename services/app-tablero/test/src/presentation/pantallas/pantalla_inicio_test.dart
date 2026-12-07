import 'package:app_tablero/src/domain/sesion.dart';
import 'package:app_tablero/src/presentation/navegacion/modulos.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_inicio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

final _sesion = Sesion(
  usuario: 'ana',
  rol: Rol.funcionario,
  token: 'jwt-de-prueba',
  expiraEn: DateTime.utc(2030),
);

void main() {
  Future<void> mostrar(
    WidgetTester tester, {
    Sesion? sesion,
    VoidCallback? alCerrarSesion,
    Map<String, WidgetBuilder> pantallas = const {},
  }) {
    return tester.pumpWidget(
      MaterialApp(
        home: PantallaInicio(
          sesion: sesion,
          alCerrarSesion: alCerrarSesion,
          pantallas: pantallas,
        ),
      ),
    );
  }

  testWidgets('datos: una tarjeta por módulo', (tester) async {
    await mostrar(tester);

    expect(find.byType(Card), findsNWidgets(modulosTablero.length));
    for (final modulo in modulosTablero) {
      expect(find.text(modulo.titulo), findsOneWidget);
      expect(find.text(modulo.descripcion), findsOneWidget);
      expect(find.text(modulo.casoDeUso), findsOneWidget);
    }
  });

  testWidgets('datos: muestra el usuario y su rol', (tester) async {
    await mostrar(tester, sesion: _sesion, alCerrarSesion: () {});

    expect(find.text('Tablero de control'), findsOneWidget);
    expect(find.text('ana · Funcionario'), findsOneWidget);
    expect(find.byTooltip('Cerrar sesión'), findsOneWidget);
  });

  testWidgets('vacío: sin sesión no muestra al usuario', (tester) async {
    await mostrar(tester);

    expect(find.textContaining(' · '), findsNothing);
    expect(find.byTooltip('Cerrar sesión'), findsNothing);
  });

  testWidgets('cerrar sesión avisa a quien la abrió', (tester) async {
    var cierres = 0;
    await mostrar(
      tester,
      sesion: _sesion,
      alCerrarSesion: () {
        cierres++;
      },
    );

    await tester.tap(find.byTooltip('Cerrar sesión'));
    await tester.pump();

    expect(cierres, 1);
  });

  testWidgets('un módulo con pantalla la abre', (tester) async {
    await mostrar(
      tester,
      pantallas: {
        'CU-02': (context) => const Scaffold(body: Text('Pantalla del padrón')),
      },
    );

    await tester.tap(find.text('Padrón'));
    await tester.pumpAndSettle();

    expect(find.text('Pantalla del padrón'), findsOneWidget);
  });

  testWidgets('un módulo sin pantalla queda desactivado', (tester) async {
    await mostrar(tester);

    final tarjeta = tester.widget<ListTile>(
      find.widgetWithText(ListTile, 'Estado de la plataforma'),
    );
    expect(tarjeta.enabled, isFalse);

    await tester.tap(find.text('Estado de la plataforma'));
    await tester.pumpAndSettle();
    expect(find.byType(PantallaInicio), findsOneWidget);
  });

  testWidgets('cumple las guías de accesibilidad', (tester) async {
    final semantica = tester.ensureSemantics();
    await mostrar(
      tester,
      sesion: _sesion,
      alCerrarSesion: () {},
      pantallas: {
        for (final modulo in modulosTablero)
          modulo.casoDeUso: (context) => const SizedBox(),
      },
    );

    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    semantica.dispose();
  });
}
