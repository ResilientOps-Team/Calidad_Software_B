import 'dart:convert';

import 'package:app_tablero/src/api/repositorio_padron_http.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';

class _ClienteFalso extends Mock implements ClienteAted {}

const String _traceId = '4bf92f3577b34da6a3ce929d0e0e4736';

RespuestaApi _respuesta(Object? cuerpo) => RespuestaApi(
      status: 200,
      json: jsonDecode(jsonEncode(cuerpo)),
      traceId: _traceId,
    );

/// Esquema `Ciudadano` de services/padron-ciudadano/api/openapi.yaml.
Map<String, Object?> _ciudadanoJson() => {
      'id': '6f1d2c3b-0a4e-4b7f-9c1d-2e3f4a5b6c7d',
      'dni': '00000001',
      'nombres': 'ROSA ELENA',
      'apellido_paterno': 'QUISPE',
      'apellido_materno': 'MAMANI',
      'fecha_nacimiento': '1980-05-17',
      'ubigeo': '130101',
      'fuentes': [
        {
          'id': 'a1b2c3d4-0000-4000-8000-000000000001',
          'fuente': 'MINAGRI',
          'codigo_origen': 'MINAGRI-0000001',
          'importacion_id': 'b1b2c3d4-0000-4000-8000-000000000001',
          'fecha_importacion': '2026-11-30T15:00:00Z',
          'datos': {'dni': '00000001', 'cultivo': 'fresa'},
        },
        {
          'id': 'a1b2c3d4-0000-4000-8000-000000000002',
          'fuente': 'MINSA',
          'codigo_origen': 'MINSA-0000042',
          'importacion_id': 'b1b2c3d4-0000-4000-8000-000000000002',
          'fecha_importacion': '2026-12-01T09:30:00Z',
          'datos': <String, Object?>{},
        },
      ],
      'creado_en': '2026-11-30T15:00:05Z',
      'campo_nuevo': 'se ignora',
    };

/// Esquema `ReporteCalidadDatos` del mismo contrato.
Map<String, Object?> _reporteJson() => {
      'generado_en': '2026-12-07T08:00:00Z',
      'registros_importados': 1000,
      'ciudadanos_unicos': 750,
      'duplicados': 250,
      'inconsistencias': {
        'total': 12,
        'por_tipo': {'dni_invalido': 4, 'fecha_invalida': 8},
      },
      'completitud': 87.5,
      'completitud_por_campo': {'dni': 99, 'ubigeo': 40.5},
      'por_fuente': [
        {'fuente': 'MINAGRI', 'registros': 600, 'completitud': 90},
        {'fuente': 'MINSA', 'registros': 400, 'completitud': 83.75},
      ],
      'importaciones_pendientes': 1,
    };

void main() {
  late _ClienteFalso cliente;
  late RepositorioPadronHttp repositorio;

  setUp(() {
    cliente = _ClienteFalso();
    repositorio = RepositorioPadronHttp(cliente);
  });

  group('buscarPorDni', () {
    void responder(Future<RespuestaApi> Function() respuesta) {
      when(
        () => cliente.get(
          '/api/v1/ciudadanos',
          consulta: any(named: 'consulta'),
        ),
      ).thenAnswer((_) => respuesta());
    }

    test('pide el DNI y lee el ciudadano con su linaje', () async {
      responder(() async => _respuesta(_ciudadanoJson()));

      final ciudadano = await repositorio.buscarPorDni('00000001');

      final consulta = verify(
        () => cliente.get(
          '/api/v1/ciudadanos',
          consulta: captureAny(named: 'consulta'),
        ),
      ).captured.single;
      expect(consulta, {'dni': '00000001'});

      expect(ciudadano, isNotNull);
      expect(ciudadano!.id, '6f1d2c3b-0a4e-4b7f-9c1d-2e3f4a5b6c7d');
      expect(ciudadano.dni, '00000001');
      expect(ciudadano.nombreCompleto, 'ROSA ELENA QUISPE MAMANI');
      expect(ciudadano.fechaNacimiento, DateTime(1980, 5, 17));
      expect(ciudadano.ubigeo, '130101');
      expect(ciudadano.creadoEn, DateTime.utc(2026, 11, 30, 15, 0, 5));
      expect(ciudadano.fuentesDistintas, ['MINAGRI', 'MINSA']);

      final primera = ciudadano.fuentes.first;
      expect(primera.codigoOrigen, 'MINAGRI-0000001');
      expect(primera.importacionId, 'b1b2c3d4-0000-4000-8000-000000000001');
      expect(primera.fechaImportacion, DateTime.utc(2026, 11, 30, 15));
      expect(primera.datos, {'dni': '00000001', 'cultivo': 'fresa'});
      expect(ciudadano.fuentes.last.datos, isEmpty);
    });

    test('acepta los campos opcionales en null', () async {
      final json = _ciudadanoJson()
        ..['dni'] = null
        ..['apellido_materno'] = null
        ..['fecha_nacimiento'] = null
        ..['ubigeo'] = null;
      responder(() async => _respuesta(json));

      final ciudadano = await repositorio.buscarPorDni('00000001');

      expect(ciudadano!.dni, isNull);
      expect(ciudadano.apellidoMaterno, isNull);
      expect(ciudadano.fechaNacimiento, isNull);
      expect(ciudadano.ubigeo, isNull);
      expect(ciudadano.nombreCompleto, 'ROSA ELENA QUISPE');
    });

    test('un 404 es "sin resultados": null (C-03)', () async {
      responder(
        () async => throw const ErrorApi(
          Problema(status: 404, title: 'Not Found'),
        ),
      );

      expect(await repositorio.buscarPorDni('00000001'), isNull);
    });

    test('otros errores se propagan', () async {
      responder(
        () async => throw const ErrorApi(
          Problema(status: 500, title: 'Internal Server Error'),
        ),
      );

      await expectLater(
        repositorio.buscarPorDni('00000001'),
        throwsA(
          isA<ErrorApi>().having((e) => e.problema.status, 'status', 500),
        ),
      );
    });

    test('sin conexión no se confunde con un 404', () async {
      responder(
        () async => throw const ErrorApi(
          Problema(status: 404, title: 'Sin conexión'),
          motivo: MotivoError.sinConexion,
        ),
      );

      await expectLater(
        repositorio.buscarPorDni('00000001'),
        throwsA(isA<ErrorApi>()),
      );
    });

    test('un DNI inválido no llama a la API', () async {
      await expectLater(
        repositorio.buscarPorDni('123'),
        throwsA(isA<ArgumentError>()),
      );
      verifyZeroInteractions(cliente);
    });

    test('una respuesta sin campos obligatorios es ErrorApi', () async {
      final json = _ciudadanoJson()..remove('nombres');
      responder(() async => _respuesta(json));

      await expectLater(
        repositorio.buscarPorDni('00000001'),
        throwsA(
          isA<ErrorApi>()
              .having((e) => e.motivo, 'motivo', MotivoError.respuestaInvalida)
              .having((e) => e.problema.detail, 'detail', r'Falta $.nombres.')
              .having((e) => e.problema.traceId, 'trace_id', _traceId),
        ),
      );
    });
  });

  group('calidadDatos', () {
    test('lee el reporte completo', () async {
      when(() => cliente.get('/api/v1/calidad-datos'))
          .thenAnswer((_) async => _respuesta(_reporteJson()));

      final reporte = await repositorio.calidadDatos();

      expect(reporte.generadoEn, DateTime.utc(2026, 12, 7, 8));
      expect(reporte.registrosImportados, 1000);
      expect(reporte.ciudadanosUnicos, 750);
      expect(reporte.duplicados, 250);
      expect(reporte.porcentajeDuplicados, 25);
      expect(reporte.inconsistencias, 12);
      expect(
        reporte.inconsistenciasOrdenadas.map((e) => e.key),
        ['fecha_invalida', 'dni_invalido'],
      );
      expect(reporte.completitud, 87.5);
      expect(reporte.completitudPorCampo, {'dni': 99, 'ubigeo': 40.5});
      expect(reporte.porFuente.map((f) => f.fuente), ['MINAGRI', 'MINSA']);
      expect(reporte.porFuente.last.registros, 400);
      expect(reporte.porFuente.last.completitud, 83.75);
      expect(reporte.importacionesPendientes, 1);
    });

    test('un conteo que no es entero es ErrorApi', () async {
      final json = _reporteJson()
        ..['inconsistencias'] = {
          'total': 1,
          'por_tipo': {'dni_invalido': 'muchos'},
        };
      when(() => cliente.get('/api/v1/calidad-datos'))
          .thenAnswer((_) async => _respuesta(json));

      await expectLater(
        repositorio.calidadDatos(),
        throwsA(
          isA<ErrorApi>().having(
            (e) => e.problema.detail,
            'detail',
            r'$.inconsistencias.por_tipo.dni_invalido no es del tipo esperado.',
          ),
        ),
      );
    });
  });
}
