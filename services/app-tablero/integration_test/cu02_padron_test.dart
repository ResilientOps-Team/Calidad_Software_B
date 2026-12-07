import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';

import 'soporte/gateway_simulado.dart';
import 'soporte/tablero.dart';

/// Escenarios de features/cu02_padron.feature (CU-02, APP-11), con cada paso
/// del archivo como comentario.
void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  const rosaCompleta = 'ROSA ELENA QUISPE MAMANI';

  // Antecedentes:
  Future<void> antecedentes(Tablero tablero) async {
    // Dado que inicié sesión como "ana" con el rol "Funcionario"
    await tablero.inicioSesion(usuario: 'ana', rol: 'Funcionario');
    // Y abrí el módulo "Padrón"
    await tablero.abroElModulo('Padrón');
  }

  escenario('La persona está en el padrón', (tablero) async {
    await antecedentes(tablero);
    final tester = tablero.tester;

    // Cuando busco el DNI "00000001"
    final reloj = await tablero.buscoElDni('00000001');

    // Entonces veo el indicador de carga en el primer cuadro
    await tester.pump();
    final indicador = reloj.elapsed;
    expect(find.byType(CircularProgressIndicator), findsOneWidget);

    // Y en 1 segundo o menos veo a "ROSA ELENA QUISPE MAMANI"
    final datos = await tablero.esperarA(find.text(rosaCompleta), reloj);
    tablero
      ..registrarTiempo('cu02_indicador_de_carga_ms', indicador)
      ..registrarTiempo('cu02_datos_ms', datos);
    expect(datos.inMilliseconds, lessThanOrEqualTo(1000));
    await tester.pumpAndSettle();

    // Y veo que sus datos vienen de "MINAGRI, MINSA"
    expect(find.text('Fuentes: MINAGRI, MINSA'), findsOneWidget);

    // Y el linaje muestra "MINAGRI · MINAGRI-0000001" y
    // "MINSA · MINSA-0000042"
    expect(find.text('MINAGRI · MINAGRI-0000001'), findsOneWidget);
    expect(find.text('MINSA · MINSA-0000042'), findsOneWidget);

    // Y la búsqueda llevó el JWT de la sesión y la cabecera traceparent
    final ingreso = tablero.gateway.peticionesA('/auth/token').single;
    expect(jsonDecode(ingreso.body), {'usuario': 'ana', 'rol': 'funcionario'});
    final busqueda = tablero.gateway.peticionesA('/api/v1/ciudadanos').single;
    expect(busqueda.url.queryParameters['dni'], '00000001');
    expect(busqueda.headers['authorization'], 'Bearer $tokenDePrueba');
    expect(
      busqueda.headers['traceparent'],
      matches(RegExp(r'^00-[0-9a-f]{32}-[0-9a-f]{16}-0[01]$')),
    );
  });

  escenario('Nadie tiene ese DNI', (tablero) async {
    await antecedentes(tablero);

    // Cuando busco el DNI "99999999"
    await tablero.buscoElDni('99999999');
    await tablero.tester.pumpAndSettle();

    // Entonces veo "No hay nadie con el DNI 99999999 en el padrón."
    expect(
      find.text('No hay nadie con el DNI 99999999 en el padrón.'),
      findsOneWidget,
    );
  });

  escenario('El DNI no tiene 8 dígitos', (tablero) async {
    await antecedentes(tablero);

    // Cuando busco el DNI "1234"
    await tablero.buscoElDni('1234');
    await tablero.tester.pumpAndSettle();

    // Entonces veo "El DNI tiene 8 dígitos."
    expect(find.text('El DNI tiene 8 dígitos.'), findsOneWidget);

    // Y el tablero no llama al padrón
    expect(tablero.gateway.peticionesA('/api/v1/ciudadanos'), isEmpty);
  });

  escenario(
    'El padrón no responde y el resto del tablero sigue operativo',
    (tablero) async {
      await antecedentes(tablero);
      final tester = tablero.tester;

      // Dado que el padrón responde 503
      tablero.gateway.padron = EstadoPadron.caido;

      // Cuando busco el DNI "00000001"
      await tablero.buscoElDni('00000001');
      await tester.pumpAndSettle();

      // Entonces el tablero reintenta la búsqueda 3 veces
      final intentos = tablero.gateway.peticionesA('/api/v1/ciudadanos');
      expect(intentos, hasLength(4));

      // Y veo el error "Servicio no disponible" con la traza de la petición
      expect(find.text('Servicio no disponible'), findsOneWidget);
      expect(find.text('El padrón no responde.'), findsOneWidget);
      final traza = intentos.last.headers['traceparent']!.split('-')[1];
      expect(find.text('Traza: $traza'), findsOneWidget);

      // Cuando vuelvo al inicio
      await tablero.vuelvoAlInicio();

      // Entonces la sesión de "ana" sigue abierta
      expect(find.text('Tablero de control'), findsOneWidget);
      expect(find.text('ana · Funcionario'), findsOneWidget);

      // Cuando el padrón se recupera y busco otra vez el DNI "00000001"
      tablero.gateway.padron = EstadoPadron.disponible;
      await tablero.abroElModulo('Padrón');
      await tablero.buscoElDni('00000001');
      await tester.pumpAndSettle();

      // Entonces veo a "ROSA ELENA QUISPE MAMANI"
      expect(find.text(rosaCompleta), findsOneWidget);
    },
  );

  escenario('La sesión vence durante la búsqueda', (tablero) async {
    await antecedentes(tablero);

    // Dado que el gateway responde 401 porque el token venció
    tablero.gateway.padron = EstadoPadron.tokenVencido;

    // Cuando busco el DNI "00000001"
    await tablero.buscoElDni('00000001');
    await tablero.tester.pumpAndSettle();

    // Entonces vuelvo al inicio de sesión con el aviso "Sesión vencida"
    expect(find.text('Iniciar sesión'), findsOneWidget);
    expect(find.text('Sesión vencida'), findsOneWidget);
    expect(find.text('Tablero de control'), findsNothing);
  });
}
