import 'dart:convert';

import 'package:app_tablero/src/api/repositorio_indicadores_http.dart';
import 'package:app_tablero/src/domain/indicadores.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';

class _ClienteFalso extends Mock implements ClienteAted {}

RespuestaApi _respuesta(Object? cuerpo) => RespuestaApi(
      status: 200,
      json: jsonDecode(jsonEncode(cuerpo)),
      traceId: '4bf92f3577b34da6a3ce929d0e0e4736',
    );

/// Esquema `IndicadoresRespuesta` de
/// services/eventos-trazabilidad/api/openapi.yaml.
Map<String, Object?> _indicadoresJson({String nivel = 'provincia'}) => {
      'nivel': nivel,
      'desde': '2026-11-01',
      'indicadores': [
        {
          'codigo': '2101',
          'nombre': 'PUNO',
          'total_eventos': 30,
          'por_tipo': {'vacunacion': 20, 'atencion_medica': 10},
          'por_turno': {'manana': 18, 'tarde': 9, 'noche': 3},
        },
        {
          'codigo': '1301',
          'nombre': 'TRUJILLO',
          'total_eventos': 12,
          'por_tipo': {'administracion_medicamento': 12},
          'por_turno': {'tarde': 12},
        },
      ],
    };

void main() {
  late _ClienteFalso cliente;
  late RepositorioIndicadoresHttp repositorio;

  setUp(() {
    cliente = _ClienteFalso();
    repositorio = RepositorioIndicadoresHttp(cliente);
    when(
      () => cliente.get(
        '/api/v1/indicadores',
        consulta: any(named: 'consulta'),
      ),
    ).thenAnswer((_) async => _respuesta(_indicadoresJson()));
  });

  Object? consultaEnviada() => verify(
        () => cliente.get(
          '/api/v1/indicadores',
          consulta: captureAny(named: 'consulta'),
        ),
      ).captured.single;

  test('pide el nivel y la fecha en AAAA-MM-DD', () async {
    await repositorio.obtener(
      nivel: NivelGeografico.provincia,
      desde: DateTime(2026, 11),
    );

    expect(consultaEnviada(), {'nivel': 'provincia', 'desde': '2026-11-01'});
  });

  test('por defecto pide regiones, sin fecha', () async {
    await repositorio.obtener();

    expect(consultaEnviada(), {'nivel': 'region'});
  });

  test('lee los indicadores con sus totales por tipo y turno', () async {
    final indicadores = await repositorio.obtener(
      nivel: NivelGeografico.provincia,
    );

    expect(indicadores.nivel, NivelGeografico.provincia);
    expect(indicadores.desde, DateTime(2026, 11));
    expect(indicadores.totalEventos, 42);

    final puno = indicadores.indicadores.first;
    expect(puno.codigo, '2101');
    expect(puno.nombre, 'PUNO');
    expect(puno.totalEventos, 30);
    expect(puno.porTipo, {'vacunacion': 20, 'atencion_medica': 10});
    expect(puno.porTurno, {'manana': 18, 'tarde': 9, 'noche': 3});
  });

  test('sin fecha mínima, desde es null', () async {
    final json = _indicadoresJson()..['desde'] = null;
    when(
      () => cliente.get(
        '/api/v1/indicadores',
        consulta: any(named: 'consulta'),
      ),
    ).thenAnswer((_) async => _respuesta(json));

    final indicadores = await repositorio.obtener();

    expect(indicadores.desde, isNull);
  });

  test('un nivel que no está en el contrato es ErrorApi', () async {
    when(
      () => cliente.get(
        '/api/v1/indicadores',
        consulta: any(named: 'consulta'),
      ),
    ).thenAnswer((_) async => _respuesta(_indicadoresJson(nivel: 'pais')));

    await expectLater(
      repositorio.obtener(),
      throwsA(
        isA<ErrorApi>()
            .having((e) => e.motivo, 'motivo', MotivoError.respuestaInvalida)
            .having(
              (e) => e.problema.detail,
              'detail',
              'Nivel geográfico desconocido: pais.',
            ),
      ),
    );
  });
}
