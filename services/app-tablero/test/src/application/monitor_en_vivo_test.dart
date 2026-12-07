import 'dart:async';

import 'package:app_tablero/src/application/carga.dart';
import 'package:app_tablero/src/application/monitor_en_vivo.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/plataforma.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';

class _RepositorioFalso extends Mock implements RepositorioPlataforma {}

const _estado = EstadoPlataforma(
  servicios: [Componente(nombre: 'gateway', enLinea: true)],
  nodos: [Componente(nombre: 'nodo-centro', enLinea: true)],
  slos: [],
);

const _caida = ErrorApi(
  Problema(
    status: 502,
    title: 'Bad Gateway',
    traceId: '4bf92f3577b34da6a3ce929d0e0e4736',
  ),
);

void main() {
  late _RepositorioFalso repositorio;
  final ahora = DateTime(2026, 12, 7, 16, 45, 9);

  setUp(() => repositorio = _RepositorioFalso());

  /// Con el intervalo por defecto: 15 s.
  MonitorEnVivo<EstadoPlataforma> crear() =>
      MonitorEnVivo<EstadoPlataforma>(repositorio.obtener, reloj: () => ahora);

  test('empieza cargando, sin datos ni error', () {
    final monitor = crear();

    expect(monitor.etapa, EtapaCarga.cargando);
    expect(monitor.datos, isNull);
    expect(monitor.error, isNull);
    expect(monitor.actualizando, isFalse);
  });

  test('con respuesta queda en datos con la hora', () async {
    when(repositorio.obtener).thenAnswer((_) async => _estado);
    final monitor = crear();

    await monitor.actualizar();

    expect(monitor.etapa, EtapaCarga.datos);
    expect(monitor.datos, same(_estado));
    expect(monitor.actualizadoEn, ahora);
  });

  test('sin ningún dato, un fallo queda en error', () async {
    when(repositorio.obtener)
        .thenAnswer((_) => Future<EstadoPlataforma>.error(_caida));
    final monitor = crear();

    await monitor.actualizar();

    expect(monitor.etapa, EtapaCarga.error);
    expect(monitor.error, same(_caida.problema));
  });

  test('reintentar tras un error vuelve a cargando', () async {
    when(repositorio.obtener)
        .thenAnswer((_) => Future<EstadoPlataforma>.error(_caida));
    final monitor = crear();
    await monitor.actualizar();
    final respuesta = Completer<EstadoPlataforma>();
    when(repositorio.obtener).thenAnswer((_) => respuesta.future);

    final reintento = monitor.actualizar();

    expect(monitor.etapa, EtapaCarga.cargando);
    respuesta.complete(_estado);
    await reintento;
    expect(monitor.etapa, EtapaCarga.datos);
    expect(monitor.error, isNull);
  });

  test('un fallo al actualizar conserva los últimos datos', () async {
    when(repositorio.obtener).thenAnswer((_) async => _estado);
    final monitor = crear();
    await monitor.actualizar();
    when(repositorio.obtener)
        .thenAnswer((_) => Future<EstadoPlataforma>.error(_caida));

    await monitor.actualizar();

    expect(monitor.etapa, EtapaCarga.datos);
    expect(monitor.datos, same(_estado));
    expect(monitor.error, same(_caida.problema));
  });

  test('no pide de nuevo mientras espera una respuesta', () async {
    final respuesta = Completer<EstadoPlataforma>();
    when(repositorio.obtener).thenAnswer((_) => respuesta.future);
    final monitor = crear();

    final primera = monitor.actualizar();
    await monitor.actualizar();
    expect(monitor.actualizando, isTrue);
    respuesta.complete(_estado);
    await primera;

    verify(repositorio.obtener).called(1);
    expect(monitor.actualizando, isFalse);
  });

  test('avisa al empezar y al terminar cada actualización', () async {
    when(repositorio.obtener).thenAnswer((_) async => _estado);
    final monitor = crear();
    var avisos = 0;
    monitor.addListener(() => avisos++);

    await monitor.actualizar();

    expect(avisos, 2);
  });

  testWidgets('se actualiza cada intervalo hasta que se cierra', (
    tester,
  ) async {
    when(repositorio.obtener).thenAnswer((_) async => _estado);
    final monitor = crear();

    await monitor.iniciar();
    verify(repositorio.obtener).called(1);

    await tester.pump(const Duration(seconds: 15));
    await tester.pump(const Duration(seconds: 15));
    verify(repositorio.obtener).called(2);

    monitor.dispose();
    await tester.pump(const Duration(seconds: 30));
    verifyNever(repositorio.obtener);
  });

  test('cerrado no vuelve a pedir ni avisa', () async {
    when(repositorio.obtener).thenAnswer((_) async => _estado);
    final monitor = crear()..dispose();

    await monitor.actualizar();

    verifyNever(repositorio.obtener);
  });

  test('si se cierra a mitad de una respuesta no avisa', () async {
    final respuesta = Completer<EstadoPlataforma>();
    when(repositorio.obtener).thenAnswer((_) => respuesta.future);
    final monitor = crear();
    var avisos = 0;
    monitor.addListener(() => avisos++);

    final actualizacion = monitor.actualizar();
    monitor.dispose();
    respuesta.complete(_estado);
    await actualizacion;

    expect(avisos, 1);
  });
}
