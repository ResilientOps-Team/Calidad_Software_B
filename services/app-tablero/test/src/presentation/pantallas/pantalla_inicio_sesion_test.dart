import 'dart:async';

import 'package:app_tablero/src/application/estado_sesion.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/sesion.dart';
import 'package:app_tablero/src/presentation/comunes/roles.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_inicio_sesion.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mocktail/mocktail.dart';

class _RepositorioFalso extends Mock implements RepositorioSesion {}

Sesion _sesion() => Sesion(
      usuario: 'ana',
      rol: Rol.autoridad,
      token: 'jwt-de-prueba',
      expiraEn: DateTime.now().add(const Duration(hours: 1)),
    );

const _rechazo = ErrorApi(
  Problema(
    status: 400,
    title: 'Solicitud inválida',
    detail: 'El usuario no puede estar vacío',
    traceId: '4bf92f3577b34da6a3ce929d0e0e4736',
  ),
);

void main() {
  late _RepositorioFalso repositorio;
  late EstadoSesion estado;

  setUpAll(() => registerFallbackValue(Rol.operador));

  setUp(() {
    repositorio = _RepositorioFalso();
    estado = EstadoSesion(repositorio);
  });

  void responder(Future<Sesion> Function() respuesta) {
    when(
      () => repositorio.iniciar(
        usuario: any(named: 'usuario'),
        rol: any(named: 'rol'),
      ),
    ).thenAnswer((_) => respuesta());
  }

  Future<void> mostrar(WidgetTester tester) {
    return tester.pumpWidget(
      MaterialApp(home: PantallaInicioSesion(estado: estado)),
    );
  }

  Future<void> ingresar(WidgetTester tester, String usuario) async {
    await tester.enterText(find.byType(TextFormField), usuario);
    await tester.tap(find.widgetWithText(FilledButton, 'Ingresar'));
    await tester.pump();
  }

  testWidgets('muestra el usuario, los tres roles y el botón', (tester) async {
    await mostrar(tester);

    expect(find.widgetWithText(TextFormField, 'Usuario'), findsOneWidget);
    for (final rol in Rol.values) {
      expect(find.widgetWithText(ChoiceChip, nombreRol(rol)), findsOneWidget);
    }
    expect(find.widgetWithText(FilledButton, 'Ingresar'), findsOneWidget);
  });

  testWidgets('sin usuario no llama al gateway', (tester) async {
    await mostrar(tester);

    await ingresar(tester, '   ');

    expect(find.text('Escribe tu usuario.'), findsOneWidget);
    verifyNever(
      () => repositorio.iniciar(
        usuario: any(named: 'usuario'),
        rol: any(named: 'rol'),
      ),
    );
  });

  testWidgets('entra con el usuario y el rol elegidos', (tester) async {
    responder(() async => _sesion());
    await mostrar(tester);

    await tester.tap(find.widgetWithText(ChoiceChip, 'Autoridad'));
    await tester.pump();
    await ingresar(tester, 'ana');

    verify(() => repositorio.iniciar(usuario: 'ana', rol: Rol.autoridad))
        .called(1);
    expect(estado.sesion?.usuario, 'ana');
  });

  testWidgets('muestra el progreso y desactiva el botón', (tester) async {
    final respuesta = Completer<Sesion>();
    responder(() => respuesta.future);
    await mostrar(tester);

    await ingresar(tester, 'ana');

    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    final boton = tester.widget<FilledButton>(find.byType(FilledButton));
    expect(boton.onPressed, isNull);

    respuesta.complete(_sesion());
    await tester.pump();
    expect(find.byType(CircularProgressIndicator), findsNothing);
  });

  testWidgets('muestra el error del gateway con su traza', (tester) async {
    responder(() => Future<Sesion>.error(_rechazo));
    await mostrar(tester);

    await ingresar(tester, 'ana');

    expect(find.text('Solicitud inválida'), findsOneWidget);
    expect(find.text('El usuario no puede estar vacío'), findsOneWidget);
    expect(
      find.text('Traza: 4bf92f3577b34da6a3ce929d0e0e4736'),
      findsOneWidget,
    );
    expect(find.widgetWithText(FilledButton, 'Ingresar'), findsOneWidget);
  });

  testWidgets('cumple las guías de accesibilidad', (tester) async {
    final semantica = tester.ensureSemantics();
    await mostrar(tester);

    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    semantica.dispose();
  });
}
