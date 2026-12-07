/// Campañas de notificación y su avance (CU-06).
///
/// Modelo de los esquemas `CampanaCrear` y `CampanaRespuesta` de
/// `services/notificaciones/api/openapi.yaml`.
library;

/// Estado de una campaña. En la API los nombres van en minúsculas y con
/// guion bajo: `en_cola`, `en_espera`, ...
enum EstadoCampana { borrador, enCola, enviando, enEspera, completada, fallida }

/// A quién va dirigida una campaña.
class CriteriosSegmentacion {
  const CriteriosSegmentacion({required this.cultivo, required this.regiones});

  /// Por ejemplo, `fresa`.
  final String cultivo;

  /// Por ejemplo, `LA LIBERTAD`.
  final List<String> regiones;
}

/// Datos para crear una campaña.
class NuevaCampana {
  const NuevaCampana({
    required this.nombre,
    required this.plantilla,
    required this.criterios,
  });

  final String nombre;

  /// Texto del mensaje que recibe cada productor.
  final String plantilla;

  final CriteriosSegmentacion criterios;
}

/// Campaña creada y su avance.
class Campana {
  const Campana({
    required this.id,
    required this.nombre,
    required this.estado,
    required this.total,
    required this.enviados,
    required this.fallidos,
    required this.mensajesPorSegundo,
    this.traceId,
  });

  final String id;
  final String nombre;
  final EstadoCampana estado;

  /// Mensajes a enviar.
  final int total;

  final int enviados;
  final int fallidos;
  final double mensajesPorSegundo;

  /// Traza con la que se creó la campaña, para buscarla en los logs.
  final String? traceId;

  /// Una campaña completada o fallida ya no cambia: la app deja de consultar
  /// su avance (observación C-11 de `api/revision-contratos.md`).
  bool get terminada =>
      estado == EstadoCampana.completada || estado == EstadoCampana.fallida;

  /// Mensajes enviados o fallidos.
  int get procesados => enviados + fallidos;

  /// Mensajes que faltan procesar; nunca negativo.
  int get pendientes {
    final faltan = total - procesados;
    return faltan < 0 ? 0 : faltan;
  }

  /// Avance de 0 a 1. Una campaña sin destinatarios ya terminó: 1.
  double get avance {
    if (total <= 0) return 1;
    return (procesados / total).clamp(0, 1).toDouble();
  }
}
