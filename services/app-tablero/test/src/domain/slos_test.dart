import 'package:app_tablero/src/domain/semaforo.dart';
import 'package:app_tablero/src/domain/slos.dart';
import 'package:flutter_test/flutter_test.dart';

/// Series de las reglas de `slo.yml` con tráfico.
const _medidas = <String, double?>{
  'ated:gateway_disponibilidad:ratio_rate1h': 0.998,
  'ated:gateway_burn_rate:5m': 0,
  'ated:gateway_burn_rate:30m': 0.1,
  'ated:gateway_burn_rate:1h': 0.2,
  'ated:gateway_burn_rate:6h': 0.3,
  'ated:api_lentas:ratio_rate1h': 0.03,
  'ated:api_burn_rate:5m': 20,
  'ated:api_burn_rate:30m': 8,
  'ated:api_burn_rate:1h': 0.6,
  'ated:api_burn_rate:6h': 0.4,
};

const _nodoCaido = AlertaPrometheus(
  nombre: 'NodoBDCaido',
  disparada: true,
  severidad: 'critica',
  sobre: 'nodo-centro',
);

const _latenciaPendiente = AlertaPrometheus(
  nombre: 'SLOLatenciaQuemaRapida',
  disparada: false,
  slo: 'latencia-api',
  severidad: 'critica',
);

PanelSlos _panel({
  Map<String, double?> medidas = _medidas,
  List<AlertaPrometheus> alertas = const [],
}) {
  return panelDelModulo7(
    medidas: medidas,
    alertas: alertas,
    nodos: 3,
    nodosCaidos: 1,
  );
}

void main() {
  test('son los 4 SLOs del módulo 7 en orden', () {
    expect(_panel().slos.map((slo) => slo.id), IdSlo.values);
    expect(_panel().slos.map((slo) => slo.resumen.nombre), [
      'Disponibilidad del gateway',
      'Latencia de /api/v1/*',
      'Errores con un nodo caído',
      'Mensajes de campaña',
    ]);
  });

  test('disponibilidad: cumplimiento, meta y burn rates por ventana', () {
    final slo = _panel().slos[0];

    expect(slo.cumplimiento, 0.998);
    expect(slo.meta, 0.99);
    expect(slo.burnRates, {'5m': 0, '30m': 0.1, '1h': 0.2, '6h': 0.3});
    expect(slo.semaforo, EstadoSemaforo.verde);
    expect(slo.medido, isTrue);
  });

  test('latencia: el cumplimiento es la fracción de peticiones rápidas', () {
    final slo = _panel().slos[1];

    expect(slo.cumplimiento, closeTo(0.97, 1e-9));
    expect(slo.meta, 0.95);
    expect(slo.burnRates['5m'], 20);
    expect(slo.semaforo, EstadoSemaforo.verde, reason: 'usa el de 1 h');
  });

  test('sin tráfico no hay mediciones ni semáforo', () {
    final panel = _panel(medidas: const {});

    expect(panel.slos[0].cumplimiento, isNull);
    expect(panel.slos[0].burnRates, {
      '5m': null,
      '30m': null,
      '1h': null,
      '6h': null,
    });
    expect(panel.slos[0].medido, isFalse);
    expect(panel.slos[0].semaforo, isNull);
    expect(panel.slos[1].cumplimiento, isNull);
  });

  test('cada SLO recibe sus alertas y las disparadas lo ponen en rojo', () {
    const disparada = AlertaPrometheus(
      nombre: 'Errores5xxConNodoCaido',
      disparada: true,
      slo: 'cero-5xx-con-nodo-caido',
    );
    final panel = _panel(
      alertas: const [_latenciaPendiente, _nodoCaido, disparada],
    );

    expect(panel.slos[1].alertas, [_latenciaPendiente]);
    expect(panel.slos[1].semaforo, EstadoSemaforo.verde, reason: 'pendiente');
    expect(panel.slos[2].alertas, [disparada]);
    expect(panel.slos[2].semaforo, EstadoSemaforo.rojo);
    expect(panel.slos[3].alertas, isEmpty);
  });

  test('lista primero las alertas disparadas', () {
    final panel = _panel(alertas: const [_latenciaPendiente, _nodoCaido]);

    expect(panel.alertas, [_nodoCaido, _latenciaPendiente]);
  });

  test('guarda los nodos de la base de datos', () {
    final panel = _panel();

    expect(panel.nodos, 3);
    expect(panel.nodosCaidos, 1);
  });

  group('vacío', () {
    test('sin mediciones ni alertas', () {
      expect(_panel(medidas: const {}).vacio, isTrue);
    });

    test('con alguna medición o alerta no está vacío', () {
      expect(_panel().vacio, isFalse);
      expect(
        _panel(medidas: const {}, alertas: const [_nodoCaido]).vacio,
        isFalse,
      );
    });
  });

  test('el SLO de mensajes no tiene meta ni mediciones', () {
    final slo = _panel().slos[3];

    expect(slo.meta, isNull);
    expect(slo.burnRates, isEmpty);
    expect(slo.medido, isFalse);
    expect(slo.semaforo, isNull);
  });
}
