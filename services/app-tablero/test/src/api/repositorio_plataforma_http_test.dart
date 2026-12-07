import 'dart:convert';

import 'package:app_tablero/src/api/lector_json.dart';
import 'package:app_tablero/src/api/repositorio_plataforma_http.dart';
import 'package:app_tablero/src/domain/semaforo.dart';
import 'package:app_tablero/src/domain/slos.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';

class _ClienteFalso extends Mock implements ClienteAted {}

const _traza = '4bf92f3577b34da6a3ce929d0e0e4736';

RespuestaApi _respuesta(Object? cuerpo) => RespuestaApi(
      status: 200,
      json: jsonDecode(jsonEncode(cuerpo)),
      traceId: _traza,
    );

/// Respuesta de `/api/v1/query` de Prometheus con un vector.
Map<String, Object?> _vector(List<Map<String, Object?>> series) => {
      'status': 'success',
      'data': {'resultType': 'vector', 'result': series},
    };

Map<String, Object?> _serie(Map<String, String> metric, String valor) => {
      'metric': metric,
      'value': [1765141200.123, valor],
    };

/// `up` con nodo-centro caído, como en la simulación de incidente.
final Map<String, Object?> _objetivos = _vector([
  _serie({'__name__': 'up', 'job': 'prometheus', 'instance': 'x'}, '1'),
  _serie({'__name__': 'up', 'job': 'gateway', 'instance': 'gateway:8082'}, '1'),
  _serie(
    {'__name__': 'up', 'job': 'servicios', 'componente': 'padron-ciudadano'},
    '1',
  ),
  _serie(
    {'__name__': 'up', 'job': 'servicios', 'componente': 'notificaciones'},
    '0',
  ),
  _serie({'__name__': 'up', 'job': 'cockroachdb', 'nodo': 'nodo-sur'}, '1'),
  _serie({'__name__': 'up', 'job': 'cockroachdb', 'nodo': 'nodo-centro'}, '0'),
  _serie({'__name__': 'up', 'job': 'cockroachdb', 'nodo': 'nodo-norte'}, '1'),
]);

final Map<String, Object?> _slos = _vector([
  _serie({'__name__': 'ated:gateway_burn_rate:1h'}, '0.4'),
  _serie({'__name__': 'ated:api_burn_rate:1h'}, 'NaN'),
  _serie(
    {
      '__name__': 'ALERTS',
      'alertname': 'Errores5xxConNodoCaido',
      'alertstate': 'firing',
      'slo': 'cero-5xx-con-nodo-caido',
    },
    '1',
  ),
  _serie(
    {
      '__name__': 'ALERTS',
      'alertname': 'SLOLatenciaQuemaRapida',
      'alertstate': 'pending',
      'slo': 'latencia-api',
    },
    '1',
  ),
  _serie(
    {
      '__name__': 'ALERTS',
      'alertname': 'NodoBDCaido',
      'alertstate': 'firing',
      'nodo': 'nodo-centro',
    },
    '1',
  ),
]);

void main() {
  late _ClienteFalso cliente;
  late RepositorioPlataformaHttp repositorio;

  setUp(() {
    cliente = _ClienteFalso();
    repositorio = RepositorioPlataformaHttp(cliente);
  });

  void responder({Object? objetivos, Object? slos}) {
    when(() => cliente.get(rutaObjetivos))
        .thenAnswer((_) async => _respuesta(objetivos ?? _objetivos));
    when(() => cliente.get(rutaSlos))
        .thenAnswer((_) async => _respuesta(slos ?? _slos));
  }

  test('consulta las dos rutas fijas de la app', () async {
    responder();

    await repositorio.obtener();

    verify(() => cliente.get('/plataforma/objetivos')).called(1);
    verify(() => cliente.get('/plataforma/slos')).called(1);
  });

  test('separa servicios y nodos y deja fuera a Prometheus', () async {
    responder();

    final estado = await repositorio.obtener();

    expect(estado.servicios.map((s) => s.nombre), [
      'gateway',
      'notificaciones',
      'padron-ciudadano',
    ]);
    expect(estado.servicios.map((s) => s.enLinea), [true, false, true]);
    expect(estado.nodos.map((n) => n.nombre), [
      'nodo-centro',
      'nodo-norte',
      'nodo-sur',
    ]);
    expect(estado.nodos.map((n) => n.enLinea), [false, true, true]);
    expect(estado.baseDeDatos, EstadoSemaforo.ambar);
  });

  test('lee los burn rates y solo las alertas disparadas', () async {
    responder();

    final slos = (await repositorio.obtener()).slos;

    expect(slos[0].burnRate, 0.4);
    expect(slos[0].semaforo, EstadoSemaforo.verde);
    expect(slos[1].conDatos, isFalse, reason: 'NaN: sin tráfico');
    expect(slos[1].alertaActiva, isFalse, reason: 'la alerta está pendiente');
    expect(slos[2].alertaActiva, isTrue);
    expect(slos[2].semaforo, EstadoSemaforo.rojo);
  });

  test('sin series de SLO quedan sin datos', () async {
    responder(slos: _vector([]));

    final slos = (await repositorio.obtener()).slos;

    expect(slos[0].conDatos, isFalse);
    expect(slos[2].alertaActiva, isFalse);
  });

  test('un nodo sin etiqueta nodo usa su instancia', () async {
    responder(
      objetivos: _vector([
        _serie({'job': 'cockroachdb', 'instance': 'db:8080'}, '1'),
        _serie({'job': 'rabbitmq'}, '1'),
      ]),
    );

    final estado = await repositorio.obtener();

    expect(estado.nodos.single.nombre, 'db:8080');
    expect(estado.servicios.single.nombre, 'rabbitmq');
  });

  test('una respuesta de Prometheus inválida es ErrorApi con su traza',
      () async {
    responder(
      objetivos: {
        'status': 'success',
        'data': {'resultType': 'matrix', 'result': <Object?>[]},
      },
    );

    await expectLater(
      repositorio.obtener(),
      throwsA(
        isA<ErrorApi>()
            .having((e) => e.motivo, 'motivo', MotivoError.respuestaInvalida)
            .having((e) => e.problema.traceId, 'traceId', _traza),
      ),
    );
  });

  test('un fallo del cliente llega a la pantalla tal cual', () async {
    const caida = ErrorApi(
      Problema(status: 502, title: 'Bad Gateway', traceId: _traza),
    );
    when(() => cliente.get(rutaObjetivos)).thenThrow(caida);

    await expectLater(repositorio.obtener(), throwsA(same(caida)));
  });

  group('panelSlos', () {
    final detalle = _vector([
      _serie({'__name__': 'ated:gateway_disponibilidad:ratio_rate1h'}, '0.995'),
      _serie({'__name__': 'ated:gateway_burn_rate:5m'}, '0'),
      _serie({'__name__': 'ated:gateway_burn_rate:1h'}, '0.5'),
      _serie({'__name__': 'ated:api_lentas:ratio_rate1h'}, '0.02'),
      _serie({'__name__': 'ated:api_burn_rate:6h'}, 'NaN'),
      _serie(
        {
          '__name__': 'ALERTS',
          'alertname': 'NodoBDCaido',
          'alertstate': 'firing',
          'severity': 'critica',
          'nodo': 'nodo-centro',
        },
        '1',
      ),
      _serie(
        {
          '__name__': 'ALERTS',
          'alertname': 'SLOLatenciaQuemaLenta',
          'alertstate': 'pending',
          'severity': 'aviso',
          'slo': 'latencia-api',
        },
        '1',
      ),
      _serie({'job': 'sin-nombre'}, '1'),
    ]);

    setUp(() {
      when(() => cliente.get(rutaObjetivos))
          .thenAnswer((_) async => _respuesta(_objetivos));
      when(() => cliente.get(rutaDetalleSlos))
          .thenAnswer((_) async => _respuesta(detalle));
    });

    test('consulta los objetivos y la ruta fija del detalle', () async {
      await repositorio.panelSlos();

      verify(() => cliente.get('/plataforma/objetivos')).called(1);
      verify(() => cliente.get('/plataforma/slos/detalle')).called(1);
    });

    test('lee cumplimiento y burn rates de cada SLO', () async {
      final slos = (await repositorio.panelSlos()).slos;

      expect(slos[0].id, IdSlo.disponibilidad);
      expect(slos[0].cumplimiento, 0.995);
      expect(slos[0].burnRates['5m'], 0);
      expect(slos[0].burnRates['1h'], 0.5);
      expect(slos[0].burnRates['30m'], isNull);
      expect(slos[1].cumplimiento, closeTo(0.98, 1e-9));
      expect(slos[1].burnRates['6h'], isNull, reason: 'NaN');
    });

    test('lee las alertas con su estado, severidad y nodo', () async {
      final panel = await repositorio.panelSlos();

      expect(panel.alertas.map((a) => a.nombre), [
        'NodoBDCaido',
        'SLOLatenciaQuemaLenta',
      ]);
      final nodo = panel.alertas.first;
      expect(nodo.disparada, isTrue);
      expect(nodo.severidad, 'critica');
      expect(nodo.sobre, 'nodo-centro');
      expect(nodo.slo, isNull);
      expect(panel.slos[1].alertas.single.disparada, isFalse);
    });

    test('cuenta los nodos caídos de la base de datos', () async {
      final panel = await repositorio.panelSlos();

      expect(panel.nodos, 3);
      expect(panel.nodosCaidos, 1);
    });

    test('una alerta sin nombre se muestra igual', () {
      final panel = panelDesdeMuestras(const [], [
        const Muestra(
          etiquetas: {'__name__': 'ALERTS', 'alertstate': 'firing'},
          valor: 1,
        ),
      ]);

      expect(panel.alertas.single.nombre, 'Alerta sin nombre');
      expect(panel.nodos, 0);
    });
  });

  group('muestrasDesdeJson', () {
    List<Muestra> leer(Map<String, Object?> json) =>
        muestrasDesdeJson(LectorJson.de(jsonDecode(jsonEncode(json))));

    test('lee etiquetas y valores; lo que no es finito es null', () {
      final muestras = leer(
        _vector([
          _serie({'job': 'a'}, '1'),
          _serie({'job': 'b'}, '+Inf'),
          _serie({'job': 'c'}, 'NaN'),
        ]),
      );

      expect(muestras.map((m) => m['job']), ['a', 'b', 'c']);
      expect(muestras.map((m) => m.valor), [1, null, null]);
    });

    test('rechaza un estado que no es success', () {
      expect(
        () => leer({'status': 'error', 'error': 'consulta inválida'}),
        throwsFormatException,
      );
    });

    test('rechaza un valor que no es [tiempo, "texto"]', () {
      expect(
        () => leer(
          _vector([
            {
              'metric': <String, Object?>{},
              'value': [1, 2],
            },
          ]),
        ),
        throwsFormatException,
      );
    });
  });
}
