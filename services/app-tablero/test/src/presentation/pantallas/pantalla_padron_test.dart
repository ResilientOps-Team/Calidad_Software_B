import 'dart:async';

import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/ciudadano.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_padron.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mocktail/mocktail.dart';

class _RepositorioFalso extends Mock implements RepositorioPadron {}

/// Ciudadano con dos registros de fuente, como el ejemplo del contrato.
final _rosa = Ciudadano(
  id: '6f1d2c3b-0a4e-4b7f-9c1d-2e3f4a5b6c7d',
  dni: '00000001',
  nombres: 'ROSA ELENA',
  apellidoPaterno: 'QUISPE',
  apellidoMaterno: 'MAMANI',
  fechaNacimiento: DateTime(1980, 5, 17),
  ubigeo: '130101',
  fuentes: [
    RegistroFuente(
      id: 'r-1',
      fuente: 'MINAGRI',
      codigoOrigen: 'MINAGRI-0000001',
      importacionId: 'i-1',
      fechaImportacion: DateTime.utc(2026, 11, 30, 15),
    ),
    RegistroFuente(
      id: 'r-2',
      fuente: 'MINSA',
      codigoOrigen: 'MINSA-0000042',
      importacionId: 'i-2',
      fechaImportacion: DateTime.utc(2026, 12, 1, 9, 30),
    ),
  ],
  creadoEn: DateTime.utc(2026, 11, 30, 15),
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

  Future<void> mostrar(WidgetTester tester) {
    return tester.pumpWidget(
      MaterialApp(home: PantallaPadron(repositorio: repositorio)),
    );
  }

  Future<void> buscar(WidgetTester tester, String dni) async {
    await tester.enterText(find.byType(TextFormField), dni);
    await tester.tap(find.widgetWithText(FilledButton, 'Buscar'));
    await tester.pump();
  }

  testWidgets('al abrir explica qué buscar', (tester) async {
    await mostrar(tester);

    expect(find.widgetWithText(TextFormField, 'DNI'), findsOneWidget);
    expect(find.textContaining('Escribe un DNI de 8 dígitos'), findsOneWidget);
  });

  testWidgets('un DNI que no tiene 8 dígitos no se busca', (tester) async {
    await mostrar(tester);

    await buscar(tester, '1234');

    expect(find.text('El DNI tiene 8 dígitos.'), findsOneWidget);
    verifyNever(() => repositorio.buscarPorDni(any()));
  });

  testWidgets('cargando: muestra el progreso', (tester) async {
    final respuesta = Completer<Ciudadano?>();
    when(() => repositorio.buscarPorDni('00000001'))
        .thenAnswer((_) => respuesta.future);
    await mostrar(tester);

    await buscar(tester, '00000001');

    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    final boton = tester.widget<FilledButton>(find.byType(FilledButton));
    expect(boton.onPressed, isNull);

    respuesta.complete(_rosa);
    await tester.pump();
    expect(find.byType(CircularProgressIndicator), findsNothing);
  });

  testWidgets('vacío: avisa que no hay nadie con ese DNI', (tester) async {
    when(() => repositorio.buscarPorDni('99999999'))
        .thenAnswer((_) async => null);
    await mostrar(tester);

    await buscar(tester, '99999999');

    expect(
      find.text('No hay nadie con el DNI 99999999 en el padrón.'),
      findsOneWidget,
    );
  });

  testWidgets('error: muestra el problema con su traza', (tester) async {
    when(() => repositorio.buscarPorDni('00000001'))
        .thenAnswer((_) => Future<Ciudadano?>.error(_caida));
    await mostrar(tester);

    await buscar(tester, '00000001');

    expect(find.text('Servicio no disponible'), findsOneWidget);
    expect(find.text('El padrón no responde.'), findsOneWidget);
    expect(
      find.text('Traza: 4bf92f3577b34da6a3ce929d0e0e4736'),
      findsOneWidget,
    );
  });

  testWidgets('datos: muestra a la persona y su linaje', (tester) async {
    when(() => repositorio.buscarPorDni('00000001'))
        .thenAnswer((_) async => _rosa);
    await mostrar(tester);

    await buscar(tester, '00000001');

    expect(find.text('ROSA ELENA QUISPE MAMANI'), findsOneWidget);
    expect(find.text('DNI: 00000001'), findsOneWidget);
    expect(find.text('Fecha de nacimiento: 17/05/1980'), findsOneWidget);
    expect(find.text('Ubigeo: 130101'), findsOneWidget);
    expect(find.text('Fuentes: MINAGRI, MINSA'), findsOneWidget);
    expect(find.text('MINAGRI · MINAGRI-0000001'), findsOneWidget);
    expect(find.text('MINSA · MINSA-0000042'), findsOneWidget);
    expect(find.text('Importado el 01/12/2026'), findsOneWidget);
  });

  testWidgets('cumple las guías de accesibilidad', (tester) async {
    when(() => repositorio.buscarPorDni('00000001'))
        .thenAnswer((_) async => _rosa);
    final semantica = tester.ensureSemantics();
    await mostrar(tester);
    await buscar(tester, '00000001');

    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    semantica.dispose();
  });
}
