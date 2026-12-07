import 'dart:async';

import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/indicadores.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_indicadores.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mocktail/mocktail.dart';

class _RepositorioFalso extends Mock implements RepositorioIndicadores {}

const _regiones = Indicadores(
  nivel: NivelGeografico.region,
  indicadores: [
    Indicador(codigo: '13', nombre: 'LA LIBERTAD', totalEventos: 60),
    Indicador(codigo: '21', nombre: 'PUNO', totalEventos: 90),
  ],
);

const _provincias = Indicadores(
  nivel: NivelGeografico.provincia,
  indicadores: [
    Indicador(codigo: '1301', nombre: 'TRUJILLO', totalEventos: 40),
    Indicador(codigo: '1302', nombre: 'ASCOPE', totalEventos: 15),
    Indicador(codigo: '2101', nombre: 'PUNO', totalEventos: 40),
  ],
);

const _caida = ErrorApi(
  Problema(
    status: 503,
    title: 'Servicio no disponible',
    traceId: '4bf92f3577b34da6a3ce929d0e0e4736',
  ),
);

void main() {
  late _RepositorioFalso repositorio;

  setUpAll(() => registerFallbackValue(NivelGeografico.region));

  /// Responde [regiones] al pedir el nivel región y `_provincias` al pedir
  /// el nivel provincia.
  void responder(Future<Indicadores> Function() regiones) {
    when(() => repositorio.obtener(nivel: any(named: 'nivel'))).thenAnswer(
      (invocacion) =>
          NivelGeografico.provincia == invocacion.namedArguments[#nivel]
              ? Future<Indicadores>.value(_provincias)
              : regiones(),
    );
  }

  setUp(() {
    repositorio = _RepositorioFalso();
    responder(() async => _regiones);
  });

  /// Pantalla alta para que la lista completa quepa sin desplazarse.
  Future<void> mostrar(WidgetTester tester) async {
    tester.view.physicalSize = const Size(1200, 2400);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      MaterialApp(home: PantallaIndicadores(repositorio: repositorio)),
    );
    await tester.pump();
  }

  Future<void> elegirNivel(WidgetTester tester, String nivel) async {
    await tester.tap(find.widgetWithText(ChoiceChip, nivel));
    await tester.pump();
    await tester.pump();
  }

  testWidgets('cargando: muestra el progreso al abrir', (tester) async {
    final respuesta = Completer<Indicadores>();
    responder(() => respuesta.future);

    await mostrar(tester);

    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    respuesta.complete(_regiones);
    await tester.pump();
    expect(find.byType(CircularProgressIndicator), findsNothing);
  });

  testWidgets('datos: regiones de mayor a menor con su total', (tester) async {
    await mostrar(tester);

    expect(find.text('150 eventos en 2 ubigeos'), findsOneWidget);
    final puno = tester.getTopLeft(find.text('PUNO'));
    final laLibertad = tester.getTopLeft(find.text('LA LIBERTAD'));
    expect(puno.dy, lessThan(laLibertad.dy));
    expect(find.text('Ubigeo 13'), findsOneWidget);
  });

  testWidgets('cambiar el nivel vuelve a pedir los datos', (tester) async {
    await mostrar(tester);

    await elegirNivel(tester, 'Provincia');

    verify(() => repositorio.obtener(nivel: NivelGeografico.provincia))
        .called(1);
    expect(find.text('TRUJILLO'), findsOneWidget);
    expect(find.text('95 eventos en 3 ubigeos'), findsOneWidget);
  });

  testWidgets('el filtro deja los ubigeos con ese prefijo', (tester) async {
    await mostrar(tester);
    await elegirNivel(tester, 'Provincia');

    await tester.enterText(find.byType(TextField), '13');
    await tester.pump();

    expect(find.text('TRUJILLO'), findsOneWidget);
    expect(find.text('ASCOPE'), findsOneWidget);
    expect(find.text('PUNO'), findsNothing);
    expect(find.text('55 eventos en 2 ubigeos'), findsOneWidget);
  });

  testWidgets('vacío: un prefijo sin ubigeos lo explica', (tester) async {
    await mostrar(tester);

    await tester.enterText(find.byType(TextField), '99');
    await tester.pump();

    expect(
      find.text('Ningún ubigeo de este nivel empieza con 99.'),
      findsOneWidget,
    );
  });

  testWidgets('vacío: un nivel sin eventos lo explica', (tester) async {
    responder(
      () async => const Indicadores(
        nivel: NivelGeografico.region,
        indicadores: [],
      ),
    );

    await mostrar(tester);

    expect(
      find.text('Todavía no hay eventos registrados en este nivel.'),
      findsOneWidget,
    );
  });

  testWidgets('error: muestra el problema y reintenta', (tester) async {
    responder(() => Future<Indicadores>.error(_caida));
    await mostrar(tester);

    expect(find.text('Servicio no disponible'), findsOneWidget);

    responder(() async => _regiones);
    await tester.tap(find.widgetWithText(FilledButton, 'Reintentar'));
    await tester.pump();
    await tester.pump();

    expect(find.text('PUNO'), findsOneWidget);
  });

  testWidgets('cumple las guías de accesibilidad', (tester) async {
    final semantica = tester.ensureSemantics();
    await mostrar(tester);

    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    semantica.dispose();
  });
}
