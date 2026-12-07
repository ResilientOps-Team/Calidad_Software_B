/// Pasos de los escenarios E2E del tablero (APP-11), con el texto de los
/// `.feature` de `integration_test/features/`.
///
/// Monta la app completa, cableada como en `AppTablero`: pantallas, estado
/// de la sesión, repositorios HTTP y el cliente del chasis, con su JWT,
/// `traceparent`, reintentos y cierre de sesión ante un 401. Solo la red es
/// falsa: el cliente habla con [GatewaySimulado].
library;

import 'package:app_tablero/src/api/repositorio_padron_http.dart';
import 'package:app_tablero/src/api/repositorio_sesion_http.dart';
import 'package:app_tablero/src/application/estado_sesion.dart';
import 'package:app_tablero/src/presentation/app.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';

import 'gateway_simulado.dart';

/// Declara un escenario de un `.feature`. [nombre] es el título del
/// escenario en el archivo: test/bdd/escenarios_test.dart comprueba que
/// cada escenario tenga su prueba con el mismo título.
void escenario(String nombre, Future<void> Function(Tablero tablero) pasos) {
  testWidgets(nombre, (tester) async {
    await pasos(Tablero(tester, GatewaySimulado()));
  });
}

/// La app en el navegador y el gateway simulado de un escenario.
class Tablero {
  Tablero(this.tester, this.gateway);

  final WidgetTester tester;
  final GatewaySimulado gateway;

  EstadoSesion? _sesion;

  /// Monta la app con el estado y los repositorios de producción sobre un
  /// `ClienteAted` que usa el gateway simulado.
  Future<void> abrirLaApp() async {
    final cliente = ClienteAted(
      base: Uri.base,
      registro: RegistroJson(
        const IdentidadServicio(servicio: 'app-tablero', version: 'e2e'),
      ),
      cliente: gateway.cliente,
      token: () => _sesion?.token,
      alNoAutorizado: () => _sesion?.expirar(),
    );
    final sesion = EstadoSesion(RepositorioSesionHttp(cliente));
    _sesion = sesion;
    await tester.pumpWidget(
      AppTablero(sesion: sesion, padron: RepositorioPadronHttp(cliente)),
    );
    await tester.pumpAndSettle();
  }

  /// Dado que inicié sesión como [usuario] con el [rol] (su nombre en
  /// pantalla, por ejemplo `Funcionario`).
  Future<void> inicioSesion({
    required String usuario,
    required String rol,
  }) async {
    await abrirLaApp();
    await tester.enterText(
      find.widgetWithText(TextFormField, 'Usuario'),
      usuario,
    );
    await tester.tap(find.widgetWithText(ChoiceChip, rol));
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Ingresar'));
    await tester.pumpAndSettle();
    expect(find.text('Tablero de control'), findsOneWidget);
    expect(find.text('$usuario · $rol'), findsOneWidget);
  }

  /// Y abrí el módulo [titulo] desde el inicio.
  Future<void> abroElModulo(String titulo) async {
    await tester.tap(find.text(titulo));
    await tester.pumpAndSettle();
  }

  /// Cuando busco el [dni]: lo escribe y pulsa Buscar. Devuelve un
  /// cronómetro que empezó justo antes de pulsar.
  Future<Stopwatch> buscoElDni(String dni) async {
    await tester.enterText(find.widgetWithText(TextFormField, 'DNI'), dni);
    final reloj = Stopwatch()..start();
    await tester.tap(find.widgetWithText(FilledButton, 'Buscar'));
    return reloj;
  }

  /// Cuando vuelvo al inicio con el botón Atrás de la barra.
  Future<void> vuelvoAlInicio() async {
    await tester.tap(find.byType(BackButton));
    await tester.pumpAndSettle();
  }

  /// Espera a que aparezca [buscado] y devuelve el tiempo de [reloj] en ese
  /// momento. Falla si pasa de [limite].
  Future<Duration> esperarA(
    Finder buscado,
    Stopwatch reloj, {
    Duration limite = const Duration(seconds: 5),
  }) async {
    while (buscado.evaluate().isEmpty) {
      if (reloj.elapsed > limite) {
        fail('No apareció $buscado en ${limite.inMilliseconds} ms.');
      }
      await tester.pump(const Duration(milliseconds: 10));
    }
    return reloj.elapsed;
  }

  /// Guarda [tiempo] en el reporte de `flutter drive`
  /// (build/integration_response_data.json), con la clave [medida].
  void registrarTiempo(String medida, Duration tiempo) {
    final datos = IntegrationTestWidgetsFlutterBinding.instance.reportData ??=
        <String, dynamic>{};
    datos[medida] = tiempo.inMilliseconds;
  }
}
