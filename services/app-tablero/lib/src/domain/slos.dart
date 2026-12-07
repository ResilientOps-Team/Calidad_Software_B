/// Panel de los SLOs del módulo 7 (APP-19): lo que mide Prometheus de cada
/// SLO, sus burn rates por ventana y las alertas de la plataforma.
///
/// Las reglas vienen de `deploy/observability/prometheus/reglas/slo.yml`.
library;

import 'package:app_tablero/src/domain/plataforma.dart';
import 'package:app_tablero/src/domain/semaforo.dart';

/// Ventanas de los burn rates, de la más corta a la más larga. La alerta
/// rápida mira 1 h y 5 min; la lenta, 6 h y 30 min.
const ventanasBurnRate = ['5m', '30m', '1h', '6h'];

/// Cuál de los 4 SLOs del módulo 7 es.
enum IdSlo {
  /// Disponibilidad del gateway ≥ 99 %.
  disponibilidad,

  /// p95 de `/api/v1/*` ≤ 300 ms.
  latencia,

  /// 0 errores 5xx al caer un nodo de la base de datos.
  ceroErroresConNodoCaido,

  /// 99 % de los mensajes de campaña en menos de 60 s.
  mensajesDeCampana,
}

/// Una alerta de Prometheus, disparada o pendiente.
class AlertaPrometheus {
  const AlertaPrometheus({
    required this.nombre,
    required this.disparada,
    this.slo,
    this.severidad,
    this.sobre,
  });

  /// Nombre de la regla, por ejemplo `NodoBDCaido`.
  final String nombre;

  /// `true` si está disparada (`firing`); `false` si aún está pendiente.
  final bool disparada;

  /// Etiqueta `slo` de la regla, si es de un SLO.
  final String? slo;

  /// `critica` o `aviso`.
  final String? severidad;

  /// El nodo o el componente afectado, si la alerta lo dice.
  final String? sobre;
}

/// Uno de los SLOs con todo lo que se sabe de él.
class DetalleSlo {
  const DetalleSlo({
    required this.id,
    required this.resumen,
    this.meta,
    this.cumplimiento,
    this.burnRates = const {},
    this.alertas = const [],
  });

  final IdSlo id;

  /// Nombre, objetivo y semáforo, los mismos que en el estado de la
  /// plataforma (APP-09).
  final EstadoSlo resumen;

  /// Fracción de eventos buenos que pide el SLO, por ejemplo 0,99.
  final double? meta;

  /// Fracción de eventos buenos de la última hora; `null` sin tráfico.
  final double? cumplimiento;

  /// Burn rate por ventana de [ventanasBurnRate]; `null` sin tráfico.
  final Map<String, double?> burnRates;

  /// Alertas de este SLO.
  final List<AlertaPrometheus> alertas;

  /// `true` si Prometheus tiene alguna medición de este SLO.
  bool get medido =>
      cumplimiento != null || burnRates.values.any((valor) => valor != null);

  EstadoSemaforo? get semaforo => resumen.semaforo;
}

/// Los 4 SLOs, las alertas de la plataforma y los nodos de la base de datos.
class PanelSlos {
  const PanelSlos({
    required this.slos,
    required this.alertas,
    required this.nodos,
    required this.nodosCaidos,
  });

  final List<DetalleSlo> slos;

  /// Todas las alertas, también las que no son de un SLO, como
  /// `NodoBDCaido`; primero las disparadas.
  final List<AlertaPrometheus> alertas;

  /// Nodos de la base de datos que consulta Prometheus.
  final int nodos;

  /// Nodos que no responden.
  final int nodosCaidos;

  /// `true` si Prometheus todavía no mide ningún SLO ni tiene alertas.
  bool get vacio => alertas.isEmpty && slos.every((slo) => !slo.medido);
}

/// Arma el panel con las series de las reglas de los SLOs.
///
/// [medidas] son los valores por nombre de serie, como
/// `ated:gateway_burn_rate:1h`; `null` si no son un número finito.
PanelSlos panelDelModulo7({
  required Map<String, double?> medidas,
  required List<AlertaPrometheus> alertas,
  required int nodos,
  required int nodosCaidos,
}) {
  final disparadas = {
    for (final alerta in alertas)
      if (alerta.disparada && alerta.slo != null) alerta.slo!,
  };
  final resumen = slosDelModulo7(
    alertasActivas: disparadas,
    burnDisponibilidad: medidas['ated:gateway_burn_rate:1h'],
    burnLatencia: medidas['ated:api_burn_rate:1h'],
  );
  List<AlertaPrometheus> delSlo(String slo) => [
        for (final alerta in alertas)
          if (alerta.slo == slo) alerta,
      ];
  Map<String, double?> burnRates(String prefijo) => {
        for (final ventana in ventanasBurnRate)
          ventana: medidas['ated:${prefijo}_burn_rate:$ventana'],
      };
  final lentas = medidas['ated:api_lentas:ratio_rate1h'];

  return PanelSlos(
    nodos: nodos,
    nodosCaidos: nodosCaidos,
    alertas: [
      for (final alerta in alertas)
        if (alerta.disparada) alerta,
      for (final alerta in alertas)
        if (!alerta.disparada) alerta,
    ],
    slos: [
      DetalleSlo(
        id: IdSlo.disponibilidad,
        resumen: resumen[0],
        meta: 0.99,
        cumplimiento: medidas['ated:gateway_disponibilidad:ratio_rate1h'],
        burnRates: burnRates('gateway'),
        alertas: delSlo('disponibilidad-gateway'),
      ),
      DetalleSlo(
        id: IdSlo.latencia,
        resumen: resumen[1],
        meta: 0.95,
        cumplimiento: lentas == null ? null : 1 - lentas,
        burnRates: burnRates('api'),
        alertas: delSlo('latencia-api'),
      ),
      DetalleSlo(
        id: IdSlo.ceroErroresConNodoCaido,
        resumen: resumen[2],
        alertas: delSlo('cero-5xx-con-nodo-caido'),
      ),
      DetalleSlo(id: IdSlo.mensajesDeCampana, resumen: resumen[3]),
    ],
  );
}
