import 'dart:async';

import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/slos.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_slos.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mocktail/mocktail.dart';

class _RepositorioFalso extends Mock implements RepositorioPlataforma {}

const _nodoCaido = AlertaPrometheus(
  nombre: 'NodoBDCaido',
  disparada: true,
  severidad: 'critica',
  sobre: 'nodo-centro',
);

const _latenciaPendiente = AlertaPrometheus(
  nombre: 'SLOLatenciaQuemaLenta',
  disparada: false,
  slo: 'latencia-api',
  severidad: 'aviso',
);

/// La simulación de incidente: `nodo-centro` caído y la latencia subiendo.
PanelSlos _durante() => panelDelModulo7(
      medidas: {
        'ated:gateway_disponibilidad:ratio_rate1h': 0.998,
        'ated:gateway_burn_rate:5m': 0,
        'ated:gateway_burn_rate:30m': 0.1,
        'ated:gateway_burn_rate:1h': 0.2,
        'ated:gateway_burn_rate:6h': 0.3,
        'ated:api_lentas:ratio_rate1h': 0.03,
        'ated:api_burn_rate:5m': 9,
        'ated:api_burn_rate:30m': 7,
        'ated:api_burn_rate:1h': 2.5,
      },
      alertas: [_nodoCaido, _latenciaPendiente],
      nodos: 3,
      nodosCaidos: 1,
    );

PanelSlos _vacio() => panelDelModulo7(
      medidas: {},
      alertas: [],
      nodos: 0,
      nodosCaidos: 0,
    );

const _sinMetricas =
    'Sin métricas todavía: el worker de notificaciones (G4) aún no publica '
    'cuánto tarda cada mensaje.';

const _caida = ErrorApi(
  Problema(
    status: 502,
    title: 'Bad Gateway',
    detail: 'Prometheus no responde.',
    traceId: '4bf92f3577b34da6a3ce929d0e0e4736',
  ),
);

void main() {
  late _RepositorioFalso repositorio;

  setUp(() => repositorio = _RepositorioFalso());

  /// Pantalla alta para que las 4 tarjetas y las alertas quepan completas.
  Future<void> mostrar(WidgetTester tester) async {
    tester.view.physicalSize = const Size(1200, 2400);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      MaterialApp(home: PantallaSlos(repositorio: repositorio)),
    );
  }

  void responder(PanelSlos Function() panel) {
    when(repositorio.panelSlos).thenAnswer((_) async => panel());
  }

  /// Textos de la tarjeta del SLO con ese nombre.
  List<String> tarjeta(WidgetTester tester, String nombre) {
    final textos = find.descendant(
      of: find.ancestor(of: find.text(nombre), matching: find.byType(Card)),
      matching: find.byType(Text),
    );
    return [
      for (final texto in tester.widgetList<Text>(textos)) texto.data ?? '',
    ];
  }

  testWidgets('cargando: muestra el progreso al abrir', (tester) async {
    final respuesta = Completer<PanelSlos>();
    when(repositorio.panelSlos).thenAnswer((_) => respuesta.future);

    await mostrar(tester);

    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    expect(find.text('SLOs del módulo 7'), findsOneWidget);
  });

  testWidgets('error: muestra el problema y reintenta', (tester) async {
    when(repositorio.panelSlos)
        .thenAnswer((_) => Future<PanelSlos>.error(_caida));
    await mostrar(tester);
    await tester.pump();

    expect(find.text('Bad Gateway'), findsOneWidget);
    expect(find.text('Prometheus no responde.'), findsOneWidget);

    responder(_durante);
    await tester.tap(find.widgetWithText(FilledButton, 'Reintentar'));
    await tester.pump();

    expect(find.text('Disponibilidad del gateway'), findsOneWidget);
    verify(repositorio.panelSlos).called(2);
  });

  testWidgets('vacío: sin mediciones lo explica', (tester) async {
    responder(_vacio);
    await mostrar(tester);
    await tester.pump();

    expect(
      find.textContaining('Prometheus todavía no mide los SLOs'),
      findsOneWidget,
    );
    expect(find.byType(Card), findsNothing);
  });

  testWidgets('datos: una tarjeta por SLO con su semáforo', (tester) async {
    responder(_durante);
    await mostrar(tester);
    await tester.pump();

    expect(find.byType(Card), findsNWidgets(4));
    expect(tarjeta(tester, 'Disponibilidad del gateway'), [
      'Disponibilidad del gateway',
      'Verde',
      'Objetivo: ≥ 99 % sin errores 5xx',
      'Respuestas sin error 5xx en la última hora: 99.8 % (meta 99.0 %)',
      'Burn rate · 5 min: 0.0 · 30 min: 0.1 · 1 h: 0.2 · 6 h: 0.3',
    ]);
    expect(tarjeta(tester, 'Latencia de /api/v1/*'), [
      'Latencia de /api/v1/*',
      'Ámbar',
      'Objetivo: p95 ≤ 300 ms',
      'Peticiones en ≤ 300 ms en la última hora: 97.0 % (meta 95.0 %)',
      'Burn rate · 5 min: 9.0 · 30 min: 7.0 · 1 h: 2.5 · 6 h: —',
      'Alerta pendiente: SLOLatenciaQuemaLenta',
    ]);
  });

  testWidgets('datos: el SLO de nodo caído y el de mensajes', (tester) async {
    responder(_durante);
    await mostrar(tester);
    await tester.pump();

    expect(tarjeta(tester, 'Errores con un nodo caído'), [
      'Errores con un nodo caído',
      'Verde',
      'Objetivo: 0 errores 5xx al caer un nodo de BD',
      'Nodos caídos: 1 de 3',
    ]);
    expect(tarjeta(tester, 'Mensajes de campaña'), [
      'Mensajes de campaña',
      'Sin datos',
      'Objetivo: 99 % en menos de 60 s',
      _sinMetricas,
    ]);
  });

  testWidgets('datos: sin tráfico ni nodos lo dice en cada SLO', (
    tester,
  ) async {
    responder(
      () => panelDelModulo7(
        medidas: {},
        alertas: [_nodoCaido],
        nodos: 0,
        nodosCaidos: 0,
      ),
    );
    await mostrar(tester);
    await tester.pump();

    expect(
      tarjeta(tester, 'Disponibilidad del gateway'),
      contains('Sin tráfico en la última hora.'),
    );
    expect(
      tarjeta(tester, 'Errores con un nodo caído'),
      contains('Sin nodos de la base de datos que medir.'),
    );
  });

  testWidgets('datos: lista las alertas, primero las disparadas', (
    tester,
  ) async {
    responder(_durante);
    await mostrar(tester);
    await tester.pump();

    final alertas = tester.widgetList<ListTile>(find.byType(ListTile)).toList();
    expect(alertas.map((a) => (a.title! as Text).data), [
      'NodoBDCaido',
      'SLOLatenciaQuemaLenta',
    ]);
    expect(
      (alertas.first.subtitle! as Text).data,
      'Severidad: critica · En: nodo-centro',
    );
    expect((alertas.first.trailing! as Text).data, 'Disparada');
    expect(
      (alertas.last.subtitle! as Text).data,
      'Severidad: aviso · SLO: latencia-api',
    );
    expect((alertas.last.trailing! as Text).data, 'Pendiente');
  });

  testWidgets('datos: sin alertas lo dice', (tester) async {
    responder(
      () => panelDelModulo7(
        medidas: {'ated:gateway_burn_rate:1h': 0.1},
        alertas: [],
        nodos: 3,
        nodosCaidos: 0,
      ),
    );
    await mostrar(tester);
    await tester.pump();

    expect(
      find.text('No hay alertas disparadas ni pendientes.'),
      findsOneWidget,
    );
    expect(find.textContaining(RegExp('^Actualizado a las ')), findsOneWidget);
  });

  testWidgets('se actualiza sola y conserva el panel si falla', (tester) async {
    responder(_vacio);
    await mostrar(tester);
    await tester.pump();
    responder(_durante);

    await tester.pump(const Duration(seconds: 15));
    await tester.pump();
    expect(find.byType(Card), findsNWidgets(4));

    when(repositorio.panelSlos)
        .thenAnswer((_) => Future<PanelSlos>.error(_caida));
    await tester.tap(find.byTooltip('Actualizar'));
    await tester.pump();

    expect(
      find.text('No se pudo actualizar; se muestra el último panel.'),
      findsOneWidget,
    );
    expect(find.byType(Card), findsNWidgets(5), reason: '4 SLOs + error');
  });

  test('detalleAlerta sin etiquetas', () {
    expect(
      detalleAlerta(const AlertaPrometheus(nombre: 'X', disparada: true)),
      'Sin detalle',
    );
  });

  testWidgets('cumple las guías de accesibilidad', (tester) async {
    final semantica = tester.ensureSemantics();
    responder(_durante);
    await mostrar(tester);
    await tester.pump();

    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    semantica.dispose();
  });
}
