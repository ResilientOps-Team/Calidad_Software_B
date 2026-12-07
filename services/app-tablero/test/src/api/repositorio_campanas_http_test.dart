import 'dart:convert';

import 'package:app_tablero/src/api/repositorio_campanas_http.dart';
import 'package:app_tablero/src/domain/campana.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';

class _ClienteFalso extends Mock implements ClienteAted {}

const String _id = '7c9e6679-7425-40de-944b-e07fc1f90ae7';
const String _traceId = '4bf92f3577b34da6a3ce929d0e0e4736';

RespuestaApi _respuesta(Object? cuerpo, {int status = 200}) => RespuestaApi(
      status: status,
      json: jsonDecode(jsonEncode(cuerpo)),
      traceId: _traceId,
    );

/// Ejemplo `FresasJapon` de services/notificaciones/api/openapi.yaml.
const NuevaCampana _fresasJapon = NuevaCampana(
  nombre: 'Fresas para Japón',
  plantilla: 'Estimado productor, su lote de fresa fue seleccionado para '
      'exportación.',
  criterios: CriteriosSegmentacion(
    cultivo: 'fresa',
    regiones: ['LA LIBERTAD', 'AREQUIPA'],
  ),
);

/// Ejemplo `FresasJaponCreada` del mismo contrato.
Map<String, Object?> _creadaJson({String estado = 'en_cola'}) => {
      'id': _id,
      'nombre': 'Fresas para Japón',
      'estado': estado,
      'total': 300000,
      'enviados': 0,
      'fallidos': 0,
      'mensajes_por_segundo': 0,
      'trace_id': _traceId,
    };

void main() {
  late _ClienteFalso cliente;
  late RepositorioCampanasHttp repositorio;

  setUp(() {
    cliente = _ClienteFalso();
    repositorio = RepositorioCampanasHttp(cliente);
  });

  group('crear', () {
    setUp(() {
      when(
        () => cliente.post('/api/v1/campanas', cuerpo: any(named: 'cuerpo')),
      ).thenAnswer((_) async => _respuesta(_creadaJson(), status: 201));
    });

    test('envía el esquema CampanaCrear', () async {
      await repositorio.crear(_fresasJapon);

      final cuerpo = verify(
        () => cliente.post(
          '/api/v1/campanas',
          cuerpo: captureAny(named: 'cuerpo'),
        ),
      ).captured.single;
      expect(cuerpo, {
        'nombre': 'Fresas para Japón',
        'plantilla': _fresasJapon.plantilla,
        'criterios': {
          'cultivo': 'fresa',
          'regiones': ['LA LIBERTAD', 'AREQUIPA'],
        },
      });
    });

    test('lee la campaña creada', () async {
      final campana = await repositorio.crear(_fresasJapon);

      expect(campana.id, _id);
      expect(campana.nombre, 'Fresas para Japón');
      expect(campana.estado, EstadoCampana.enCola);
      expect(campana.total, 300000);
      expect(campana.procesados, 0);
      expect(campana.mensajesPorSegundo, 0);
      expect(campana.traceId, _traceId);
      expect(campana.terminada, isFalse);
    });
  });

  group('obtener', () {
    test('pide la campaña por su id y lee el avance', () async {
      final json = _creadaJson(estado: 'enviando')
        ..['enviados'] = 150000
        ..['fallidos'] = 0
        ..['mensajes_por_segundo'] = 1250.5;
      when(() => cliente.get('/api/v1/campanas/$_id'))
          .thenAnswer((_) async => _respuesta(json));

      final campana = await repositorio.obtener(_id);

      expect(campana.estado, EstadoCampana.enviando);
      expect(campana.avance, 0.5);
      expect(campana.mensajesPorSegundo, 1250.5);
    });

    test('codifica el id en la ruta', () async {
      when(() => cliente.get('/api/v1/campanas/a%2Fb'))
          .thenAnswer((_) async => _respuesta(_creadaJson()));

      await repositorio.obtener('a/b');

      verify(() => cliente.get('/api/v1/campanas/a%2Fb')).called(1);
    });

    test('acepta trace_id en null (C-08)', () async {
      final json = _creadaJson()..['trace_id'] = null;
      when(() => cliente.get('/api/v1/campanas/$_id'))
          .thenAnswer((_) async => _respuesta(json));

      final campana = await repositorio.obtener(_id);

      expect(campana.traceId, isNull);
    });

    test('un estado que no está en el contrato es ErrorApi', () async {
      when(() => cliente.get('/api/v1/campanas/$_id'))
          .thenAnswer((_) async => _respuesta(_creadaJson(estado: 'pausada')));

      await expectLater(
        repositorio.obtener(_id),
        throwsA(
          isA<ErrorApi>().having(
            (e) => e.problema.detail,
            'detail',
            'Estado de campaña desconocido: pausada.',
          ),
        ),
      );
    });
  });

  test('cada estado del contrato tiene su código', () async {
    expect(codigosEstado.keys, EstadoCampana.values);
    for (final entrada in codigosEstado.entries) {
      when(() => cliente.get('/api/v1/campanas/$_id')).thenAnswer(
        (_) async => _respuesta(_creadaJson(estado: entrada.value)),
      );

      final campana = await repositorio.obtener(_id);

      expect(campana.estado, entrada.key, reason: entrada.value);
    }
  });

  test('campanaAJson usa los nombres del contrato', () {
    expect(
      campanaAJson(_fresasJapon).keys,
      ['nombre', 'plantilla', 'criterios'],
    );
  });
}
