import 'dart:async';

import 'package:app_tablero/src/application/busqueda_padron.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/ciudadano.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';

class _RepositorioFalso extends Mock implements RepositorioPadron {}

Ciudadano _ciudadano(String dni) => Ciudadano(
      id: 'c-$dni',
      dni: dni,
      nombres: 'ROSA ELENA',
      apellidoPaterno: 'QUISPE',
      fuentes: const [],
      creadoEn: DateTime.utc(2026, 11, 30),
    );

const _caida = ErrorApi(
  Problema(
    status: 503,
    title: 'Servicio no disponible',
    traceId: '4bf92f3577b34da6a3ce929d0e0e4736',
  ),
);

void main() {
  late _RepositorioFalso repositorio;
  late BusquedaPadron busqueda;

  setUp(() {
    repositorio = _RepositorioFalso();
    busqueda = BusquedaPadron(repositorio);
  });

  test('empieza en la etapa inicial, sin DNI ni resultado', () {
    expect(busqueda.etapa, EtapaBusqueda.inicial);
    expect(busqueda.dni, isNull);
    expect(busqueda.ciudadano, isNull);
    expect(busqueda.error, isNull);
  });

  test('pasa por cargando y encuentra al ciudadano', () async {
    final respuesta = Completer<Ciudadano?>();
    when(() => repositorio.buscarPorDni('00000001'))
        .thenAnswer((_) => respuesta.future);

    final pendiente = busqueda.buscar(' 00000001 ');
    expect(busqueda.etapa, EtapaBusqueda.cargando);
    expect(busqueda.dni, '00000001');
    respuesta.complete(_ciudadano('00000001'));
    await pendiente;

    expect(busqueda.etapa, EtapaBusqueda.encontrado);
    expect(busqueda.ciudadano?.dni, '00000001');
  });

  test('sin coincidencias queda en sin resultados', () async {
    when(() => repositorio.buscarPorDni('99999999'))
        .thenAnswer((_) async => null);

    await busqueda.buscar('99999999');

    expect(busqueda.etapa, EtapaBusqueda.sinResultados);
    expect(busqueda.ciudadano, isNull);
  });

  test('un fallo de la API queda en error con su problema', () async {
    when(() => repositorio.buscarPorDni('00000001'))
        .thenAnswer((_) => Future<Ciudadano?>.error(_caida));

    await busqueda.buscar('00000001');

    expect(busqueda.etapa, EtapaBusqueda.error);
    expect(busqueda.error, same(_caida.problema));
  });

  test('una búsqueda nueva borra el resultado anterior', () async {
    when(() => repositorio.buscarPorDni('00000001'))
        .thenAnswer((_) => Future<Ciudadano?>.error(_caida));
    when(() => repositorio.buscarPorDni('00000002'))
        .thenAnswer((_) async => _ciudadano('00000002'));
    await busqueda.buscar('00000001');

    await busqueda.buscar('00000002');

    expect(busqueda.etapa, EtapaBusqueda.encontrado);
    expect(busqueda.error, isNull);
  });

  test('si llegan dos búsquedas, solo cuenta la última', () async {
    final lenta = Completer<Ciudadano?>();
    when(() => repositorio.buscarPorDni('00000001'))
        .thenAnswer((_) => lenta.future);
    when(() => repositorio.buscarPorDni('00000002'))
        .thenAnswer((_) async => _ciudadano('00000002'));

    final primera = busqueda.buscar('00000001');
    await busqueda.buscar('00000002');
    lenta.complete(_ciudadano('00000001'));
    await primera;

    expect(busqueda.dni, '00000002');
    expect(busqueda.ciudadano?.dni, '00000002');
  });

  test('si la búsqueda vieja falla después, no pisa a la nueva', () async {
    final lenta = Completer<Ciudadano?>();
    when(() => repositorio.buscarPorDni('00000001'))
        .thenAnswer((_) => lenta.future);
    when(() => repositorio.buscarPorDni('00000002'))
        .thenAnswer((_) async => null);

    final primera = busqueda.buscar('00000001');
    await busqueda.buscar('00000002');
    lenta.completeError(_caida);
    await primera;

    expect(busqueda.etapa, EtapaBusqueda.sinResultados);
    expect(busqueda.error, isNull);
  });

  test('avisa a la pantalla al empezar y al terminar', () async {
    when(() => repositorio.buscarPorDni('00000001'))
        .thenAnswer((_) async => null);
    final etapas = <EtapaBusqueda>[];
    busqueda.addListener(() => etapas.add(busqueda.etapa));

    await busqueda.buscar('00000001');

    expect(etapas, [EtapaBusqueda.cargando, EtapaBusqueda.sinResultados]);
  });
}
