import 'dart:math';

/// Largo exacto de una cabecera `traceparent` de la versión `00`.
const int _largoV00 = 55;

final RegExp _hexMinuscula = RegExp(r'^[0-9a-f]+$');

/// Traza de W3C Trace Context (https://www.w3.org/TR/trace-context/).
///
/// El [traceId] es el `trace_id` de los logs y de los errores. El [spanId]
/// identifica el tramo que llama: es el `parent-id` de la cabecera que se
/// envía.
class Traza {
  /// Crea una traza con identificadores ya validados.
  const Traza({
    required this.traceId,
    required this.spanId,
    this.muestreada = true,
  });

  /// Empieza una traza nueva con identificadores aleatorios.
  factory Traza.nueva({Random? aleatorio}) {
    final generador = aleatorio ?? Random.secure();
    return Traza(
      traceId: nuevoId(16, aleatorio: generador),
      spanId: nuevoId(8, aleatorio: generador),
    );
  }

  /// 32 caracteres hexadecimales en minúscula, nunca todos ceros.
  final String traceId;

  /// 16 caracteres hexadecimales en minúscula, nunca todos ceros.
  final String spanId;

  /// Indicador `sampled` de la cabecera.
  final bool muestreada;

  /// Cabecera `traceparent` de esta traza, en la versión `00`.
  String get traceparent =>
      '00-$traceId-$spanId-${muestreada ? '01' : '00'}';

  /// Tramo nuevo de la misma traza: mismo [traceId] y otro [spanId].
  ///
  /// Cada petición saliente, incluido cada reintento, usa un tramo propio.
  Traza hija({Random? aleatorio}) => Traza(
        traceId: traceId,
        spanId: nuevoId(8, aleatorio: aleatorio),
        muestreada: muestreada,
      );

  @override
  String toString() => 'Traza($traceparent)';
}

/// Lee una cabecera `traceparent`; `null` si falta o es inválida.
///
/// Una cabecera inválida se ignora (no es un error): quien llama empieza una
/// traza nueva, como pide la especificación (secciones 3.2.2.3 y 4.3).
Traza? leerTraceparent(String? cabecera) {
  if (cabecera == null) return null;
  final valor = cabecera.trim();
  if (valor.length < _largoV00) return null;
  final version = valor.substring(0, 2);
  if (!_esHex(version, 2) || version == 'ff') return null;
  // La versión 00 mide exactamente 55; una superior puede traer más campos
  // después de un "-".
  if (version == '00' && valor.length != _largoV00) return null;
  if (valor.length > _largoV00 && valor[_largoV00] != '-') return null;
  if (valor[2] != '-' || valor[35] != '-' || valor[52] != '-') return null;
  final traceId = valor.substring(3, 35);
  final parentId = valor.substring(36, 52);
  final flags = valor.substring(53, 55);
  if (!_esHex(traceId, 32) || !_esHex(parentId, 16) || !_esHex(flags, 2)) {
    return null;
  }
  if (_soloCeros(traceId) || _soloCeros(parentId)) return null;
  return Traza(
    traceId: traceId,
    spanId: parentId,
    muestreada: int.parse(flags, radix: 16).isOdd,
  );
}

/// Identificador aleatorio de [bytes] bytes en hexadecimal minúscula.
///
/// Nunca devuelve un identificador de solo ceros, que W3C considera inválido.
String nuevoId(int bytes, {Random? aleatorio}) {
  final generador = aleatorio ?? Random.secure();
  String id;
  do {
    final buffer = StringBuffer();
    for (var i = 0; i < bytes; i++) {
      buffer.write(generador.nextInt(256).toRadixString(16).padLeft(2, '0'));
    }
    id = buffer.toString();
  } while (_soloCeros(id));
  return id;
}

bool _esHex(String texto, int largo) =>
    texto.length == largo && _hexMinuscula.hasMatch(texto);

bool _soloCeros(String texto) => !texto.contains(RegExp('[^0]'));
