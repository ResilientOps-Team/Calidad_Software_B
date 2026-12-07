import 'dart:async';

import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/campana.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_campanas.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mocktail/mocktail.dart';

class _RepositorioFalso extends Mock implements RepositorioCampanas {}

Campana _campana(EstadoCampana estado, {int enviados = 0}) => Campana(
      id: 'c-1',
      nombre: 'Fresas para Japón',
      estado: estado,
      total: 200,
      enviados: enviados,
      fallidos: 0,
      mensajesPorSegundo: 1000,
      traceId: '4bf92f3577b34da6a3ce929d0e0e4736',
    );

const _rechazo = ErrorApi(
  Problema(
    status: 400,
    title: 'Solicitud inválida',
    detail: 'No hay productores con esos criterios.',
    traceId: '0af7651916cd43dd8448eb211c80319c',
  ),
);

const _caida = ErrorApi(
  Problema(
    status: 503,
    title: 'Servicio no disponible',
    detail: 'Notificaciones no responde.',
    traceId: '0af7651916cd43dd8448eb211c80319c',
  ),
);

void main() {
  late _RepositorioFalso repositorio;

  setUpAll(
    () => registerFallbackValue(
      const NuevaCampana(
        nombre: '',
        plantilla: '',
        criterios: CriteriosSegmentacion(cultivo: '', regiones: []),
      ),
    ),
  );

  setUp(() => repositorio = _RepositorioFalso());

  /// Pantalla alta para que el formulario y el avance quepan completos.
  Future<void> mostrar(WidgetTester tester) async {
    tester.view.physicalSize = const Size(1200, 2400);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      MaterialApp(home: PantallaCampanas(repositorio: repositorio)),
    );
  }

  Future<void> llenarYCrear(WidgetTester tester) async {
    Finder campo(String etiqueta) =>
        find.widgetWithText(TextFormField, etiqueta);
    await tester.enterText(campo('Nombre'), 'Fresas para Japón');
    await tester.enterText(campo('Mensaje'), 'Su lote fue seleccionado.');
    await tester.enterText(campo('Cultivo'), 'fresa');
    await tester.enterText(campo('Regiones'), 'la libertad, arequipa ,');
    await tester.tap(find.widgetWithText(FilledButton, 'Crear campaña'));
    await tester.pump();
    await tester.pump();
  }

  /// Avanza el reloj una consulta del avance y redibuja.
  Future<void> esperarConsulta(WidgetTester tester) async {
    await tester.pump(const Duration(seconds: 2));
    await tester.pump();
  }

  testWidgets('vacío: sin campaña muestra el formulario', (tester) async {
    await mostrar(tester);

    for (final etiqueta in ['Nombre', 'Mensaje', 'Cultivo', 'Regiones']) {
      expect(find.widgetWithText(TextFormField, etiqueta), findsOneWidget);
    }
    expect(find.widgetWithText(FilledButton, 'Crear campaña'), findsOneWidget);
    expect(find.byType(LinearProgressIndicator), findsNothing);
    verifyZeroInteractions(repositorio);
  });

  testWidgets('sin datos no crea la campaña', (tester) async {
    await mostrar(tester);

    await tester.tap(find.widgetWithText(FilledButton, 'Crear campaña'));
    await tester.pump();

    expect(find.text('Escribe el nombre de la campaña.'), findsOneWidget);
    expect(find.text('Escribe al menos una región.'), findsOneWidget);
    verifyNever(() => repositorio.crear(any()));
  });

  testWidgets('envía las regiones en mayúsculas', (tester) async {
    when(() => repositorio.crear(any()))
        .thenAnswer((_) async => _campana(EstadoCampana.completada));
    await mostrar(tester);

    await llenarYCrear(tester);

    final capturadas = verify(() => repositorio.crear(captureAny())).captured;
    final nueva = capturadas.single as NuevaCampana;
    expect(nueva.nombre, 'Fresas para Japón');
    expect(nueva.criterios.cultivo, 'fresa');
    expect(nueva.criterios.regiones, ['LA LIBERTAD', 'AREQUIPA']);
  });

  testWidgets('cargando: muestra el progreso mientras crea', (tester) async {
    final respuesta = Completer<Campana>();
    when(() => repositorio.crear(any())).thenAnswer((_) => respuesta.future);
    await mostrar(tester);

    await llenarYCrear(tester);

    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    final boton = tester.widget<FilledButton>(find.byType(FilledButton));
    expect(boton.onPressed, isNull);

    respuesta.complete(_campana(EstadoCampana.completada));
    await tester.pump();
    expect(find.text('La campaña terminó.'), findsOneWidget);
  });

  testWidgets('datos: sigue el avance hasta que termina', (tester) async {
    when(() => repositorio.crear(any()))
        .thenAnswer((_) async => _campana(EstadoCampana.enCola));
    final avances = [
      _campana(EstadoCampana.enviando, enviados: 100),
      _campana(EstadoCampana.completada, enviados: 200),
    ];
    when(() => repositorio.obtener('c-1'))
        .thenAnswer((_) async => avances.removeAt(0));
    await mostrar(tester);

    await llenarYCrear(tester);
    expect(find.text('Estado: En cola'), findsOneWidget);
    expect(find.text('0 de 200 mensajes procesados (0.0 %)'), findsOneWidget);
    expect(
      find.text('Traza: 4bf92f3577b34da6a3ce929d0e0e4736'),
      findsOneWidget,
    );

    await esperarConsulta(tester);
    expect(find.text('Estado: Enviando'), findsOneWidget);
    expect(
      find.text('100 de 200 mensajes procesados (50.0 %)'),
      findsOneWidget,
    );

    await esperarConsulta(tester);
    expect(find.text('Estado: Completada'), findsOneWidget);
    expect(find.text('La campaña terminó.'), findsOneWidget);
    verify(() => repositorio.obtener('c-1')).called(2);
  });

  testWidgets('error: si el POST falla no reintenta', (tester) async {
    when(() => repositorio.crear(any()))
        .thenAnswer((_) => Future<Campana>.error(_rechazo));
    await mostrar(tester);

    await llenarYCrear(tester);

    expect(find.text('Solicitud inválida'), findsOneWidget);
    expect(
      find.text('No hay productores con esos criterios.'),
      findsOneWidget,
    );
    expect(find.widgetWithText(FilledButton, 'Crear campaña'), findsOneWidget);
    verify(() => repositorio.crear(any())).called(1);
  });

  testWidgets('error: una consulta fallida se muestra y sigue', (tester) async {
    when(() => repositorio.crear(any()))
        .thenAnswer((_) async => _campana(EstadoCampana.enviando));
    final respuestas = <Future<Campana> Function()>[
      () => Future<Campana>.error(_caida),
      () async => _campana(EstadoCampana.completada, enviados: 200),
    ];
    when(() => repositorio.obtener('c-1'))
        .thenAnswer((_) => respuestas.removeAt(0)());
    await mostrar(tester);
    await llenarYCrear(tester);

    await esperarConsulta(tester);
    expect(find.text('Servicio no disponible'), findsOneWidget);
    expect(find.text('Estado: Enviando'), findsOneWidget);
    expect(
      find.text('El avance se actualiza cada 2 segundos.'),
      findsOneWidget,
    );

    await esperarConsulta(tester);
    expect(find.text('Servicio no disponible'), findsNothing);
    expect(find.text('Estado: Completada'), findsOneWidget);
    verify(() => repositorio.obtener('c-1')).called(2);
  });

  testWidgets('al terminar permite crear otra campaña', (tester) async {
    when(() => repositorio.crear(any()))
        .thenAnswer((_) async => _campana(EstadoCampana.fallida));
    await mostrar(tester);
    await llenarYCrear(tester);

    await tester.tap(find.widgetWithText(FilledButton, 'Crear otra campaña'));
    await tester.pump();

    expect(find.widgetWithText(FilledButton, 'Crear campaña'), findsOneWidget);
  });

  testWidgets('cumple las guías de accesibilidad', (tester) async {
    final semantica = tester.ensureSemantics();
    await mostrar(tester);

    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    semantica.dispose();
  });
}
