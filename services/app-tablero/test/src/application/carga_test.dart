import 'dart:async';

import 'package:app_tablero/src/application/carga.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';

const _caida = ErrorApi(
  Problema(
    status: 503,
    title: 'Servicio no disponible',
    traceId: '4bf92f3577b34da6a3ce929d0e0e4736',
  ),
);

void main() {
  test('empieza cargando, sin datos ni error', () {
    final carga = Carga<String>(() async => 'datos');

    expect(carga.etapa, EtapaCarga.cargando);
    expect(carga.datos, isNull);
    expect(carga.error, isNull);
  });

  test('con respuesta queda en datos', () async {
    final carga = Carga<String>(() async => 'reporte');

    await carga.cargar();

    expect(carga.etapa, EtapaCarga.datos);
    expect(carga.datos, 'reporte');
  });

  test('un fallo de la API queda en error con su problema', () async {
    final carga = Carga<String>(() => Future<String>.error(_caida));

    await carga.cargar();

    expect(carga.etapa, EtapaCarga.error);
    expect(carga.error, same(_caida.problema));
    expect(carga.datos, isNull);
  });

  test('reintentar borra el error anterior', () async {
    var fallar = true;
    final carga = Carga<String>(
      () => fallar
          ? Future<String>.error(_caida)
          : Future<String>.value('reporte'),
    );
    await carga.cargar();
    fallar = false;

    await carga.cargar();

    expect(carga.etapa, EtapaCarga.datos);
    expect(carga.error, isNull);
  });

  test('si llegan dos cargas, solo cuenta la última', () async {
    final respuestas = [Completer<String>(), Completer<String>()];
    var pedidas = 0;
    final carga = Carga<String>(() => respuestas[pedidas++].future);

    final primera = carga.cargar();
    final segunda = carga.cargar();
    respuestas[1].complete('nueva');
    await segunda;
    respuestas[0].complete('vieja');
    await primera;

    expect(carga.datos, 'nueva');
  });

  test('si la carga vieja falla después, no pisa a la nueva', () async {
    final respuestas = [Completer<String>(), Completer<String>()];
    var pedidas = 0;
    final carga = Carga<String>(() => respuestas[pedidas++].future);

    final primera = carga.cargar();
    final segunda = carga.cargar();
    respuestas[1].complete('nueva');
    await segunda;
    respuestas[0].completeError(_caida);
    await primera;

    expect(carga.etapa, EtapaCarga.datos);
    expect(carga.error, isNull);
  });

  test('avisa a la pantalla al empezar y al terminar', () async {
    final carga = Carga<String>(() async => 'reporte');
    final etapas = <EtapaCarga>[];
    carga.addListener(() => etapas.add(carga.etapa));

    await carga.cargar();

    expect(etapas, [EtapaCarga.cargando, EtapaCarga.datos]);
  });
}
