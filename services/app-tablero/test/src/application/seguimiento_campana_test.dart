import 'dart:async';

import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/application/seguimiento_campana.dart';
import 'package:app_tablero/src/domain/campana.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';

class _RepositorioFalso extends Mock implements RepositorioCampanas {}

const _nueva = NuevaCampana(
  nombre: 'Fresas para Japón',
  plantilla: 'Su lote fue seleccionado.',
  criterios: CriteriosSegmentacion(cultivo: 'fresa', regiones: ['LA LIBERTAD']),
);

Campana _campana(EstadoCampana estado, {int enviados = 0}) => Campana(
      id: 'c-1',
      nombre: 'Fresas para Japón',
      estado: estado,
      total: 200,
      enviados: enviados,
      fallidos: 0,
      mensajesPorSegundo: 1000,
    );

const _rechazo = ErrorApi(
  Problema(
    status: 400,
    title: 'Solicitud inválida',
    traceId: '4bf92f3577b34da6a3ce929d0e0e4736',
  ),
);

void main() {
  late _RepositorioFalso repositorio;
  late List<Duration> esperas;
  late SeguimientoCampana seguimiento;

  setUpAll(() => registerFallbackValue(_nueva));

  setUp(() {
    repositorio = _RepositorioFalso();
    esperas = [];
    seguimiento = SeguimientoCampana(
      repositorio,
      esperar: (espera) async => esperas.add(espera),
    );
  });

  /// Cada consulta del avance responde la siguiente campaña de [avances].
  void avanzar(List<Campana> avances) {
    final pendientes = [...avances];
    when(() => repositorio.obtener('c-1'))
        .thenAnswer((_) async => pendientes.removeAt(0));
  }

  test('empieza sin campaña, sin error y sin crear', () {
    expect(seguimiento.campana, isNull);
    expect(seguimiento.error, isNull);
    expect(seguimiento.creando, isFalse);
  });

  test('crea la campaña y la sigue hasta que termina', () async {
    when(() => repositorio.crear(any()))
        .thenAnswer((_) async => _campana(EstadoCampana.enCola));
    avanzar([
      _campana(EstadoCampana.enviando, enviados: 100),
      _campana(EstadoCampana.completada, enviados: 200),
    ]);

    await seguimiento.crear(_nueva);

    expect(seguimiento.campana?.estado, EstadoCampana.completada);
    expect(seguimiento.campana?.enviados, 200);
    verify(() => repositorio.obtener('c-1')).called(2);
    expect(esperas, [const Duration(seconds: 2), const Duration(seconds: 2)]);
  });

  test('una campaña fallida también deja de consultarse', () async {
    when(() => repositorio.crear(any()))
        .thenAnswer((_) async => _campana(EstadoCampana.enviando));
    avanzar([_campana(EstadoCampana.fallida)]);

    await seguimiento.crear(_nueva);

    expect(seguimiento.campana?.estado, EstadoCampana.fallida);
    verify(() => repositorio.obtener('c-1')).called(1);
  });

  test('si el POST falla, no reintenta ni consulta el avance', () async {
    when(() => repositorio.crear(any()))
        .thenAnswer((_) => Future<Campana>.error(_rechazo));

    await seguimiento.crear(_nueva);

    expect(seguimiento.campana, isNull);
    expect(seguimiento.error, same(_rechazo.problema));
    expect(seguimiento.creando, isFalse);
    verify(() => repositorio.crear(any())).called(1);
    verifyNever(() => repositorio.obtener(any()));
  });

  test('un fallo al consultar el avance no detiene el seguimiento', () async {
    when(() => repositorio.crear(any()))
        .thenAnswer((_) async => _campana(EstadoCampana.enviando));
    var consultas = 0;
    when(() => repositorio.obtener('c-1')).thenAnswer((_) async {
      consultas++;
      if (consultas == 1) throw _rechazo;
      return _campana(EstadoCampana.completada, enviados: 200);
    });

    await seguimiento.crear(_nueva);

    expect(consultas, 2);
    expect(seguimiento.campana?.estado, EstadoCampana.completada);
    expect(seguimiento.error, isNull);
  });

  test('crear otra deja de seguir la campaña anterior', () async {
    final pausa = Completer<void>();
    seguimiento = SeguimientoCampana(
      repositorio,
      esperar: (_) => pausa.future,
    );
    when(() => repositorio.crear(any()))
        .thenAnswer((_) async => _campana(EstadoCampana.enviando));

    final creacion = seguimiento.crear(_nueva);
    await Future<void>.delayed(Duration.zero);
    seguimiento.reiniciar();
    pausa.complete();
    await creacion;

    expect(seguimiento.campana, isNull);
    verifyNever(() => repositorio.obtener(any()));
  });

  test('al cerrar la pantalla deja de consultar', () async {
    final pausa = Completer<void>();
    seguimiento = SeguimientoCampana(
      repositorio,
      esperar: (_) => pausa.future,
    );
    when(() => repositorio.crear(any()))
        .thenAnswer((_) async => _campana(EstadoCampana.enviando));

    final creacion = seguimiento.crear(_nueva);
    await Future<void>.delayed(Duration.zero);
    seguimiento.dispose();
    pausa.complete();
    await creacion;

    verifyNever(() => repositorio.obtener(any()));
  });

  test('avisa mientras crea y cuando cambia el avance', () async {
    when(() => repositorio.crear(any()))
        .thenAnswer((_) async => _campana(EstadoCampana.enviando));
    avanzar([_campana(EstadoCampana.completada, enviados: 200)]);
    final creando = <bool>[];
    seguimiento.addListener(() => creando.add(seguimiento.creando));

    await seguimiento.crear(_nueva);

    expect(creando, [true, false, false]);
  });
}
