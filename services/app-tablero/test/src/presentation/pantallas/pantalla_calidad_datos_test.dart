import 'dart:async';

import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/calidad_datos.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_calidad_datos.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mocktail/mocktail.dart';

class _RepositorioFalso extends Mock implements RepositorioPadron {}

/// Reporte como el ejemplo del contrato `ReporteCalidadDatos` del padrón.
final _reporte = ReporteCalidadDatos(
  generadoEn: DateTime.utc(2026, 12, 7, 8),
  registrosImportados: 1000,
  ciudadanosUnicos: 750,
  duplicados: 250,
  inconsistencias: 12,
  inconsistenciasPorTipo: const {'dni_invalido': 4, 'fecha_invalida': 8},
  completitud: 87.5,
  completitudPorCampo: const {'dni': 99, 'ubigeo': 40.5},
  porFuente: const [
    CalidadPorFuente(fuente: 'MINAGRI', registros: 600, completitud: 90),
    CalidadPorFuente(fuente: 'MINSA', registros: 400, completitud: 83.4),
  ],
  importacionesPendientes: 1,
);

final _sinImportaciones = ReporteCalidadDatos(
  generadoEn: DateTime.utc(2026, 12, 7, 8),
  registrosImportados: 0,
  ciudadanosUnicos: 0,
  duplicados: 0,
  inconsistencias: 0,
  completitud: 0,
  importacionesPendientes: 0,
);

const _caida = ErrorApi(
  Problema(
    status: 503,
    title: 'Servicio no disponible',
    detail: 'El padrón no responde.',
    traceId: '4bf92f3577b34da6a3ce929d0e0e4736',
  ),
);

void main() {
  late _RepositorioFalso repositorio;

  setUp(() => repositorio = _RepositorioFalso());

  void responder(Future<ReporteCalidadDatos> Function() respuesta) {
    when(() => repositorio.calidadDatos()).thenAnswer((_) => respuesta());
  }

  /// Pantalla alta para que el reporte completo quepa sin desplazarse: un
  /// `ListView` no construye lo que queda fuera de la vista.
  Future<void> mostrar(WidgetTester tester) async {
    tester.view.physicalSize = const Size(1200, 2400);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      MaterialApp(home: PantallaCalidadDatos(repositorio: repositorio)),
    );
    await tester.pump();
  }

  Finder texto(String valor) => find.text(valor, skipOffstage: false);

  testWidgets('cargando: muestra el progreso al abrir', (tester) async {
    final respuesta = Completer<ReporteCalidadDatos>();
    responder(() => respuesta.future);

    await mostrar(tester);

    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    respuesta.complete(_reporte);
    await tester.pump();
    expect(find.byType(CircularProgressIndicator), findsNothing);
  });

  testWidgets('vacío: sin importaciones lo explica', (tester) async {
    responder(() async => _sinImportaciones);

    await mostrar(tester);

    expect(find.textContaining('Todavía no hay importaciones'), findsOneWidget);
  });

  testWidgets('error: muestra el problema y reintenta', (tester) async {
    responder(() => Future<ReporteCalidadDatos>.error(_caida));
    await mostrar(tester);

    expect(find.text('Servicio no disponible'), findsOneWidget);
    expect(
      find.text('Traza: 4bf92f3577b34da6a3ce929d0e0e4736'),
      findsOneWidget,
    );

    responder(() async => _reporte);
    await tester.tap(find.widgetWithText(FilledButton, 'Reintentar'));
    await tester.pump();
    await tester.pump();

    expect(find.text('Registros importados'), findsOneWidget);
  });

  testWidgets('datos: muestra las cifras generales', (tester) async {
    responder(() async => _reporte);

    await mostrar(tester);

    expect(texto('1000'), findsOneWidget);
    expect(texto('750'), findsOneWidget);
    expect(texto('250 (25.0 %)'), findsOneWidget);
    expect(texto('12'), findsOneWidget);
    expect(texto('87.5 %'), findsOneWidget);
    expect(texto('1'), findsOneWidget);
  });

  testWidgets('datos: inconsistencias de mayor a menor', (tester) async {
    responder(() async => _reporte);

    await mostrar(tester);

    final fecha = tester.getTopLeft(texto('fecha invalida'));
    final dni = tester.getTopLeft(texto('dni invalido'));
    expect(fecha.dy, lessThan(dni.dy));
  });

  testWidgets('datos: campos menos completos y fuentes', (tester) async {
    responder(() async => _reporte);

    await mostrar(tester);

    expect(texto('40.5 %'), findsOneWidget);
    expect(texto('99.0 %'), findsOneWidget);
    expect(texto('MINAGRI'), findsOneWidget);
    expect(texto('600 registros'), findsOneWidget);
    expect(texto('83.4 %'), findsOneWidget);
    expect(texto('Generado el 07/12/2026'), findsOneWidget);
  });

  testWidgets('actualizar vuelve a pedir el reporte', (tester) async {
    responder(() async => _reporte);
    await mostrar(tester);

    await tester.tap(find.byTooltip('Actualizar'));
    await tester.pump();

    verify(() => repositorio.calidadDatos()).called(2);
  });

  testWidgets('cumple las guías de accesibilidad', (tester) async {
    responder(() async => _reporte);
    final semantica = tester.ensureSemantics();
    await mostrar(tester);

    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    semantica.dispose();
  });
}
