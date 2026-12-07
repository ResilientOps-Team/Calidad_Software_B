/// Error de la API en *Problem Details* (RFC 9457) con el `trace_id`.
///
/// Es lo que la app muestra al usuario: [title] y [detail] legibles y el
/// [traceId] para copiarlo en un reporte.
class Problema {
  /// Crea un problema.
  const Problema({
    required this.status,
    required this.title,
    this.type = 'about:blank',
    this.detail = '',
    this.traceId = '',
  });

  /// Lee el cuerpo `application/problem+json` de una respuesta.
  ///
  /// [status] es el código HTTP de la respuesta (el estándar exige que el
  /// campo `status` sea igual). Los campos que faltan o no son texto se
  /// completan: el título según [status] y el `trace_id` con [traceId], el
  /// de la petición.
  factory Problema.desdeJson(
    Map<String, Object?> json, {
    required int status,
    String traceId = '',
  }) {
    return Problema(
      status: status,
      title: _texto(json['title']) ?? tituloDeEstado(status),
      type: _texto(json['type']) ?? 'about:blank',
      detail: _texto(json['detail']) ?? '',
      traceId: _texto(json['trace_id']) ?? traceId,
    );
  }

  /// Código HTTP; `0` si no hubo respuesta (tiempo agotado, sin conexión).
  final int status;

  /// URI del tipo de problema.
  final String type;

  /// Resumen corto del tipo de problema.
  final String title;

  /// Explicación de este caso concreto.
  final String detail;

  /// Identificador de la traza de la petición (32 hexadecimales).
  final String traceId;

  @override
  String toString() => 'Problema($status $title, trace_id: $traceId)';
}

/// Motivo por el que falló una llamada a la API.
enum MotivoError {
  /// El servidor respondió con un código 4xx o 5xx.
  respuesta,

  /// El servidor no respondió dentro del tiempo límite.
  tiempoAgotado,

  /// No se pudo conectar con el servidor.
  sinConexion,

  /// La respuesta correcta no traía un JSON válido.
  respuestaInvalida,
}

/// Excepción de toda llamada fallida del cliente HTTP del chasis.
///
/// Siempre trae un [problema] que se puede mostrar, también cuando no hubo
/// respuesta del servidor.
class ErrorApi implements Exception {
  /// Crea el error.
  const ErrorApi(this.problema, {this.motivo = MotivoError.respuesta});

  /// El error, listo para mostrar.
  final Problema problema;

  /// Por qué falló la llamada.
  final MotivoError motivo;

  /// `true` con un 401: la sesión venció o no hay token.
  bool get noAutorizado =>
      motivo == MotivoError.respuesta && problema.status == 401;

  @override
  String toString() => 'ErrorApi(${motivo.name}): $problema';
}

/// `true` si [contentType] es JSON: `application/json` o un `+json`, como
/// `application/problem+json`.
bool esJson(String? contentType) {
  if (contentType == null) return false;
  final tipo = contentType.split(';').first.trim().toLowerCase();
  return tipo == 'application/json' ||
      (tipo.startsWith('application/') && tipo.endsWith('+json'));
}

/// Título legible para un código HTTP, cuando el servidor no manda uno.
String tituloDeEstado(int status) {
  return switch (status) {
    400 => 'Solicitud inválida',
    401 => 'Sesión no válida',
    403 => 'Acceso denegado',
    404 => 'No encontrado',
    409 => 'Conflicto',
    422 => 'Datos inválidos',
    429 => 'Demasiadas solicitudes',
    500 => 'Error interno del servidor',
    502 => 'Error en el gateway',
    503 => 'Servicio no disponible',
    504 => 'El gateway no obtuvo respuesta',
    _ => 'Error HTTP $status',
  };
}

String? _texto(Object? valor) =>
    valor is String && valor.trim().isNotEmpty ? valor : null;
