import 'package:app_tablero/src/application/estado_sesion.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/calidad_datos.dart';
import 'package:app_tablero/src/domain/indicadores.dart';
import 'package:app_tablero/src/domain/plataforma.dart';
import 'package:app_tablero/src/domain/sesion.dart';
import 'package:app_tablero/src/presentation/app.dart';
import 'package:app_tablero/src/presentation/navegacion/modulos.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_calidad_datos.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_campanas.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_indicadores.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_inicio.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_inicio_sesion.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_padron.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_plataforma.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mocktail/mocktail.dart';

class _RepositorioFalso extends Mock implements RepositorioSesion {}

class _PadronFalso extends Mock implements RepositorioPadron {}

class _IndicadoresFalso extends Mock implements RepositorioIndicadores {}

class _CampanasFalso extends Mock implements RepositorioCampanas {}

class _PlataformaFalsa extends Mock implements RepositorioPlataforma {}

void main() {
  late EstadoSesion estado;

  setUpAll(() {
    registerFallbackValue(Rol.operador);
    registerFallbackValue(NivelGeografico.region);
  });

  setUp(() {
    final repositorio = _RepositorioFalso();
    when(
      () => repositorio.iniciar(
        usuario: any(named: 'usuario'),
        rol: any(named: 'rol'),
      ),
    ).thenAnswer(
      (_) async => Sesion(
        usuario: 'ana',
        rol: Rol.autoridad,
        token: 'jwt-de-prueba',
        expiraEn: DateTime.now().add(const Duration(hours: 1)),
      ),
    );
    estado = EstadoSesion(repositorio);
  });

  Future<void> conSesion(WidgetTester tester) async {
    final padron = _PadronFalso();
    when(padron.calidadDatos).thenAnswer(
      (_) async => ReporteCalidadDatos(
        generadoEn: DateTime.utc(2026, 12, 7),
        registrosImportados: 0,
        ciudadanosUnicos: 0,
        duplicados: 0,
        inconsistencias: 0,
        completitud: 0,
        importacionesPendientes: 0,
      ),
    );
    final indicadores = _IndicadoresFalso();
    when(() => indicadores.obtener(nivel: any(named: 'nivel'))).thenAnswer(
      (_) async => const Indicadores(
        nivel: NivelGeografico.region,
        indicadores: [],
      ),
    );
    final plataforma = _PlataformaFalsa();
    when(plataforma.obtener).thenAnswer(
      (_) async => const EstadoPlataforma(servicios: [], nodos: [], slos: []),
    );
    await estado.iniciar(usuario: 'ana', rol: Rol.autoridad);
    await tester.pumpWidget(
      AppTablero(
        sesion: estado,
        padron: padron,
        indicadores: indicadores,
        campanas: _CampanasFalso(),
        plataforma: plataforma,
      ),
    );
  }

  testWidgets('usa el título de ATED-Perú', (tester) async {
    await tester.pumpWidget(AppTablero(sesion: estado));

    final app = tester.widget<MaterialApp>(find.byType(MaterialApp));
    expect(app.title, AppTablero.titulo);
  });

  testWidgets('sin sesión abre el inicio de sesión', (tester) async {
    await tester.pumpWidget(AppTablero(sesion: estado));

    expect(find.byType(PantallaInicioSesion), findsOneWidget);
    expect(find.byType(PantallaInicio), findsNothing);
  });

  testWidgets('sin estado propio pide iniciar sesión', (tester) async {
    await tester.pumpWidget(const AppTablero());

    expect(find.byType(PantallaInicioSesion), findsOneWidget);
  });

  testWidgets('con sesión abre la pantalla de inicio', (tester) async {
    await conSesion(tester);

    expect(find.byType(PantallaInicio), findsOneWidget);
    expect(find.text('Tablero de control'), findsOneWidget);
    expect(find.text('ana · Autoridad'), findsOneWidget);
  });

  testWidgets('muestra un módulo por pantalla planificada', (tester) async {
    await conSesion(tester);

    for (final modulo in modulosTablero) {
      expect(find.text(modulo.titulo), findsOneWidget);
      expect(find.text(modulo.casoDeUso), findsOneWidget);
    }
  });

  testWidgets('cerrar sesión vuelve al inicio de sesión', (tester) async {
    await conSesion(tester);

    await tester.tap(find.byTooltip('Cerrar sesión'));
    await tester.pump();

    expect(find.byType(PantallaInicioSesion), findsOneWidget);
    expect(estado.sesion, isNull);
  });

  testWidgets('un 401 vuelve al inicio con el aviso', (tester) async {
    await conSesion(tester);

    estado.expirar();
    await tester.pump();

    expect(find.byType(PantallaInicioSesion), findsOneWidget);
    expect(find.text(sesionVencida.title), findsOneWidget);
  });

  testWidgets('el módulo Padrón abre su pantalla', (tester) async {
    await conSesion(tester);

    await tester.tap(find.text('Padrón'));
    await tester.pumpAndSettle();

    expect(find.byType(PantallaPadron), findsOneWidget);
  });

  testWidgets('el módulo Estado de la plataforma abre su pantalla', (
    tester,
  ) async {
    await conSesion(tester);

    await tester.tap(find.text('Estado de la plataforma'));
    await tester.pumpAndSettle();

    expect(find.byType(PantallaPlataforma), findsOneWidget);
  });

  testWidgets('un 401 dentro del padrón vuelve al inicio', (tester) async {
    await conSesion(tester);
    await tester.tap(find.text('Padrón'));
    await tester.pumpAndSettle();

    estado.expirar();
    await tester.pumpAndSettle();

    expect(find.byType(PantallaPadron), findsNothing);
    expect(find.byType(PantallaInicioSesion), findsOneWidget);
  });

  testWidgets('el módulo Calidad de datos abre su pantalla', (tester) async {
    await conSesion(tester);

    await tester.tap(find.text('Calidad de datos'));
    await tester.pumpAndSettle();

    expect(find.byType(PantallaCalidadDatos), findsOneWidget);
  });

  testWidgets('el módulo Indicadores abre su pantalla', (tester) async {
    await conSesion(tester);

    await tester.tap(find.text('Indicadores'));
    await tester.pumpAndSettle();

    expect(find.byType(PantallaIndicadores), findsOneWidget);
  });

  testWidgets('el módulo Campañas abre su pantalla', (tester) async {
    await conSesion(tester);

    await tester.tap(find.text('Campañas'));
    await tester.pumpAndSettle();

    expect(find.byType(PantallaCampanas), findsOneWidget);
  });
}
