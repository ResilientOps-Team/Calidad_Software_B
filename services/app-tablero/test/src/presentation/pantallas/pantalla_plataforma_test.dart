import 'dart:async';

import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/plataforma.dart';
import 'package:app_tablero/src/domain/slos.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_plataforma.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_slos.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mocktail/mocktail.dart';

class _RepositorioFalso extends Mock implements RepositorioPlataforma {}

const _servicios = <Componente>[
  Componente(nombre: 'gateway', enLinea: true),
  Componente(nombre: 'notificaciones', enLinea: true),
  Componente(nombre: 'padron-ciudadano', enLinea: true),
];

/// La simulación de incidente: `nodo-centro` apagado.
EstadoPlataforma _sinNodoCentro() => EstadoPlataforma(
      servicios: _servicios,
      nodos: const [
        Componente(nombre: 'nodo-centro', enLinea: false),
        Componente(nombre: 'nodo-norte', enLinea: true),
        Componente(nombre: 'nodo-sur', enLinea: true),
      ],
      slos: slosDelModulo7(
        alertasActivas: {},
        burnDisponibilidad: 0.4,
        burnLatencia: 2.5,
      ),
    );

EstadoPlataforma _todoEnLinea() => EstadoPlataforma(
      servicios: _servicios,
      nodos: const [
        Componente(nombre: 'nodo-centro', enLinea: true),
        Componente(nombre: 'nodo-norte', enLinea: true),
        Componente(nombre: 'nodo-sur', enLinea: true),
      ],
      slos: slosDelModulo7(alertasActivas: {}),
    );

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

  /// Pantalla alta para que las tres secciones quepan completas.
  Future<void> mostrar(WidgetTester tester) async {
    tester.view.physicalSize = const Size(1200, 2400);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      MaterialApp(home: PantallaPlataforma(repositorio: repositorio)),
    );
  }

  void responder(EstadoPlataforma Function() estado) {
    when(repositorio.obtener).thenAnswer((_) async => estado());
  }

  /// Lo que dice el semáforo de la fila con ese título.
  String semaforoDe(WidgetTester tester, String titulo) {
    final fila = tester.widget<ListTile>(find.widgetWithText(ListTile, titulo));
    return (fila.trailing! as Text).data!;
  }

  String detalleDe(WidgetTester tester, String titulo) {
    final fila = tester.widget<ListTile>(find.widgetWithText(ListTile, titulo));
    return (fila.subtitle! as Text).data!;
  }

  testWidgets('cargando: muestra el progreso al abrir', (tester) async {
    final respuesta = Completer<EstadoPlataforma>();
    when(repositorio.obtener).thenAnswer((_) => respuesta.future);

    await mostrar(tester);

    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    final boton = tester.widget<IconButton>(find.byType(IconButton));
    expect(boton.onPressed, isNull);
  });

  testWidgets('error: muestra el problema y reintenta', (tester) async {
    when(repositorio.obtener)
        .thenAnswer((_) => Future<EstadoPlataforma>.error(_caida));
    await mostrar(tester);
    await tester.pump();

    expect(find.text('Bad Gateway'), findsOneWidget);
    expect(find.text('Prometheus no responde.'), findsOneWidget);
    expect(
      find.text('Traza: 4bf92f3577b34da6a3ce929d0e0e4736'),
      findsOneWidget,
    );

    responder(_todoEnLinea);
    await tester.tap(find.widgetWithText(FilledButton, 'Reintentar'));
    await tester.pump();

    expect(find.text('Servicios'), findsOneWidget);
    verify(repositorio.obtener).called(2);
  });

  testWidgets('vacío: sin servicios ni nodos lo explica', (tester) async {
    responder(
      () => const EstadoPlataforma(servicios: [], nodos: [], slos: []),
    );
    await mostrar(tester);
    await tester.pump();

    expect(
      find.textContaining('Prometheus todavía no tiene servicios'),
      findsOneWidget,
    );
    expect(find.text('Servicios'), findsNothing);
  });

  testWidgets('datos: sin nodo-centro la BD queda en ámbar y lo demás verde', (
    tester,
  ) async {
    responder(_sinNodoCentro);
    await mostrar(tester);
    await tester.pump();

    expect(semaforoDe(tester, 'Réplicas'), 'Ámbar');
    expect(
      detalleDe(tester, 'Réplicas'),
      '2 de 3 nodos en línea · sigue con quórum',
    );
    expect(semaforoDe(tester, 'nodo-centro'), 'Rojo');
    expect(detalleDe(tester, 'nodo-centro'), 'No responde');
    expect(semaforoDe(tester, 'nodo-norte'), 'Verde');
    expect(semaforoDe(tester, 'nodo-sur'), 'Verde');
    for (final servicio in _servicios) {
      expect(semaforoDe(tester, servicio.nombre), 'Verde');
      expect(detalleDe(tester, servicio.nombre), 'En línea');
    }
  });

  testWidgets('datos: cada SLO con su semáforo y su medición', (tester) async {
    responder(_sinNodoCentro);
    await mostrar(tester);
    await tester.pump();

    expect(semaforoDe(tester, 'Disponibilidad del gateway'), 'Verde');
    expect(
      detalleDe(tester, 'Disponibilidad del gateway'),
      '≥ 99 % sin errores 5xx · Burn rate 1 h: 0.4',
    );
    expect(semaforoDe(tester, 'Latencia de /api/v1/*'), 'Ámbar');
    expect(semaforoDe(tester, 'Errores con un nodo caído'), 'Verde');
    expect(
      detalleDe(tester, 'Errores con un nodo caído'),
      '0 errores 5xx al caer un nodo de BD · Cumple',
    );
    expect(semaforoDe(tester, 'Mensajes de campaña'), 'Sin datos');
    expect(
      detalleDe(tester, 'Mensajes de campaña'),
      '99 % en menos de 60 s · Sin datos todavía',
    );
  });

  testWidgets('datos: una alerta activa pone el SLO en rojo', (tester) async {
    responder(
      () => EstadoPlataforma(
        servicios: _servicios,
        nodos: const [],
        slos: slosDelModulo7(alertasActivas: {'cero-5xx-con-nodo-caido'}),
      ),
    );
    await mostrar(tester);
    await tester.pump();

    expect(semaforoDe(tester, 'Errores con un nodo caído'), 'Rojo');
    expect(
      detalleDe(tester, 'Errores con un nodo caído'),
      '0 errores 5xx al caer un nodo de BD · Alerta activa',
    );
    expect(find.text('Réplicas'), findsNothing);
  });

  testWidgets('datos: la BD sin quórum queda en rojo', (tester) async {
    responder(
      () => const EstadoPlataforma(
        servicios: _servicios,
        nodos: [
          Componente(nombre: 'nodo-centro', enLinea: false),
          Componente(nombre: 'nodo-norte', enLinea: false),
          Componente(nombre: 'nodo-sur', enLinea: true),
        ],
        slos: [],
      ),
    );
    await mostrar(tester);
    await tester.pump();

    expect(semaforoDe(tester, 'Réplicas'), 'Rojo');
    expect(detalleDe(tester, 'Réplicas'), '1 de 3 nodos en línea · sin quórum');
  });

  testWidgets('datos: dice cuándo se actualizó y cada cuánto', (tester) async {
    responder(_todoEnLinea);
    await mostrar(tester);
    await tester.pump();

    expect(
      find.textContaining(RegExp(r'^Actualizado a las \d\d:\d\d:\d\d')),
      findsOneWidget,
    );
    expect(find.textContaining('se actualiza cada 15 s'), findsOneWidget);
    expect(semaforoDe(tester, 'Réplicas'), 'Verde');
    expect(detalleDe(tester, 'Réplicas'), '3 de 3 nodos en línea');
  });

  testWidgets('se actualiza sola cada 15 s', (tester) async {
    final estados = [_sinNodoCentro(), _todoEnLinea()];
    when(repositorio.obtener).thenAnswer((_) async => estados.removeAt(0));
    await mostrar(tester);
    await tester.pump();
    expect(semaforoDe(tester, 'Réplicas'), 'Ámbar');

    await tester.pump(const Duration(seconds: 15));
    await tester.pump();

    expect(semaforoDe(tester, 'Réplicas'), 'Verde');
  });

  testWidgets('si falla una actualización muestra el último estado', (
    tester,
  ) async {
    responder(_sinNodoCentro);
    await mostrar(tester);
    await tester.pump();
    when(repositorio.obtener)
        .thenAnswer((_) => Future<EstadoPlataforma>.error(_caida));

    await tester.tap(find.byTooltip('Actualizar'));
    await tester.pump();

    expect(
      find.text('No se pudo actualizar; se muestra el último estado.'),
      findsOneWidget,
    );
    expect(find.text('Bad Gateway'), findsOneWidget);
    expect(semaforoDe(tester, 'nodo-centro'), 'Rojo');
  });

  testWidgets('abre el detalle de los SLOs', (tester) async {
    responder(_sinNodoCentro);
    when(repositorio.panelSlos).thenAnswer(
      (_) async => panelDelModulo7(
        medidas: {},
        alertas: [],
        nodos: 3,
        nodosCaidos: 1,
      ),
    );
    await mostrar(tester);
    await tester.pump();

    await tester.tap(find.text('Ver el detalle de los SLOs'));
    await tester.pumpAndSettle();

    expect(find.byType(PantallaSlos), findsOneWidget);
    verify(repositorio.panelSlos).called(1);
  });

  testWidgets('cumple las guías de accesibilidad', (tester) async {
    final semantica = tester.ensureSemantics();
    responder(_sinNodoCentro);
    await mostrar(tester);
    await tester.pump();

    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    semantica.dispose();
  });
}
