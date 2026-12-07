/// Estado de la plataforma (CU-07, APP-09): servicios, nodos de la base de
/// datos y SLOs del módulo 7, según lo que mide Prometheus.
library;

import 'package:app_tablero/src/domain/semaforo.dart';

/// Un servicio o un nodo que Prometheus consulta.
class Componente {
  const Componente({required this.nombre, required this.enLinea});

  final String nombre;

  /// `true` si Prometheus leyó sus métricas en la última consulta
  /// (`up == 1`).
  final bool enLinea;

  /// Verde si está en línea; rojo si no responde.
  EstadoSemaforo get semaforo =>
      enLinea ? EstadoSemaforo.verde : EstadoSemaforo.rojo;
}

/// Semáforo del *burn rate* de un SLO: verde si gasta el presupuesto de
/// error a lo sumo al ritmo permitido (≤ 1), ámbar si lo gasta más rápido y
/// rojo desde 14,4, el umbral de la alerta rápida de
/// `deploy/observability/prometheus/reglas/slo.yml`.
final Slo sloBurnRate = Slo(
  umbral: 14.4,
  margen: 13.4,
  sentido: Sentido.menorEsMejor,
);

/// Uno de los SLOs del módulo 7 y su medición actual.
class EstadoSlo {
  const EstadoSlo({
    required this.nombre,
    required this.objetivo,
    required this.conDatos,
    this.burnRate,
    this.alertaActiva = false,
  });

  final String nombre;

  /// El objetivo en palabras, por ejemplo `≥ 99 %`.
  final String objetivo;

  /// `false` si Prometheus todavía no tiene con qué medirlo, por ejemplo
  /// sin tráfico o sin las métricas del servicio.
  final bool conDatos;

  /// Burn rate de la última hora, si el SLO tiene presupuesto de error.
  final double? burnRate;

  /// `true` si hay una alerta de este SLO disparada en Prometheus.
  final bool alertaActiva;

  /// Color del SLO, o `null` si no hay datos para medirlo.
  EstadoSemaforo? get semaforo {
    if (!conDatos) return null;
    if (alertaActiva) return EstadoSemaforo.rojo;
    final valor = burnRate;
    if (valor == null) return EstadoSemaforo.verde;
    return sloBurnRate.evaluar(valor);
  }
}

/// Servicios, nodos de la base de datos y SLOs en un momento dado.
class EstadoPlataforma {
  const EstadoPlataforma({
    required this.servicios,
    required this.nodos,
    required this.slos,
  });

  /// Gateway, servicios, worker y broker, en orden alfabético.
  final List<Componente> servicios;

  /// Nodos de la base de datos, en orden alfabético.
  final List<Componente> nodos;

  final List<EstadoSlo> slos;

  /// `true` si Prometheus todavía no tiene servicios ni nodos que consultar.
  bool get vacio => servicios.isEmpty && nodos.isEmpty;

  /// Nodos que responden.
  int get nodosEnLinea => nodos.where((nodo) => nodo.enLinea).length;

  /// Semáforo de la base de datos, que replica cada dato en 3 nodos:
  /// verde con todos los nodos; ámbar si cae alguno pero queda la mayoría
  /// (quórum), y rojo sin quórum. `null` si no hay nodos que consultar.
  EstadoSemaforo? get baseDeDatos {
    if (nodos.isEmpty) return null;
    if (nodosEnLinea == nodos.length) return EstadoSemaforo.verde;
    if (nodosEnLinea * 2 > nodos.length) return EstadoSemaforo.ambar;
    return EstadoSemaforo.rojo;
  }
}

/// Los 4 SLOs del módulo 7 (docs/proyecto/04-plan-por-modulos.md) con lo
/// que mide Prometheus.
///
/// [burnDisponibilidad] y [burnLatencia] son los burn rates de la última
/// hora, `null` si no hay tráfico con qué calcularlos. [alertasActivas] son
/// las etiquetas `slo` de las alertas disparadas.
List<EstadoSlo> slosDelModulo7({
  required Set<String> alertasActivas,
  double? burnDisponibilidad,
  double? burnLatencia,
}) {
  return [
    EstadoSlo(
      nombre: 'Disponibilidad del gateway',
      objetivo: '≥ 99 % sin errores 5xx',
      conDatos: burnDisponibilidad != null,
      burnRate: burnDisponibilidad,
      alertaActiva: alertasActivas.contains('disponibilidad-gateway'),
    ),
    EstadoSlo(
      nombre: 'Latencia de /api/v1/*',
      objetivo: 'p95 ≤ 300 ms',
      conDatos: burnLatencia != null,
      burnRate: burnLatencia,
      alertaActiva: alertasActivas.contains('latencia-api'),
    ),
    EstadoSlo(
      nombre: 'Errores con un nodo caído',
      objetivo: '0 errores 5xx al caer un nodo de BD',
      conDatos: true,
      alertaActiva: alertasActivas.contains('cero-5xx-con-nodo-caido'),
    ),
    const EstadoSlo(
      nombre: 'Mensajes de campaña',
      objetivo: '99 % en menos de 60 s',
      conDatos: false,
    ),
  ];
}
