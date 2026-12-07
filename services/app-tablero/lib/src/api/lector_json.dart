/// Lectura de las respuestas JSON de la API.
library;

import 'package:ated_chasis/ated_chasis.dart';

/// Lee un objeto JSON y convierte sus campos al tipo esperado.
///
/// Un campo obligatorio que falta, o cualquier campo con otro tipo, lanza
/// [FormatException]. Los campos que el modelo no usa se ignoran, para
/// tolerar versiones nuevas compatibles del contrato.
class LectorJson {
  LectorJson(this._json, {this.ruta = r'$'});

  /// Lee [valor] como objeto JSON; [FormatException] si no lo es.
  factory LectorJson.de(Object? valor, {String ruta = r'$'}) {
    if (valor is Map<String, Object?>) return LectorJson(valor, ruta: ruta);
    throw FormatException('$ruta no es un objeto JSON.');
  }

  final Map<String, Object?> _json;

  /// Ubicación del objeto en la respuesta, para los mensajes de error.
  final String ruta;

  String texto(String campo) => _exigir<String>(campo);

  String? textoOpcional(String campo) => _opcional<String>(campo);

  int entero(String campo) => _exigir<int>(campo);

  double numero(String campo) => _exigir<num>(campo).toDouble();

  /// Fecha u hora en ISO-8601 (`2026-12-04` o `2026-12-04T21:15:30Z`).
  DateTime fecha(String campo) => _fecha(campo, texto(campo));

  DateTime? fechaOpcional(String campo) {
    final valor = textoOpcional(campo);
    return valor == null ? null : _fecha(campo, valor);
  }

  LectorJson objeto(String campo) =>
      LectorJson.de(_exigir<Object>(campo), ruta: '$ruta.$campo');

  List<LectorJson> objetos(String campo) {
    final lista = _exigir<List<Object?>>(campo);
    return [
      for (var i = 0; i < lista.length; i++)
        LectorJson.de(lista[i], ruta: '$ruta.$campo[$i]'),
    ];
  }

  /// Lista JSON con elementos de cualquier tipo, como el par
  /// `[marca de tiempo, "valor"]` de una muestra de Prometheus.
  List<Object?> lista(String campo) => _exigir<List<Object?>>(campo);

  List<String> textos(String campo) {
    final lista = _exigir<List<Object?>>(campo);
    return [
      for (var i = 0; i < lista.length; i++)
        _como<String>(lista[i], '$ruta.$campo[$i]'),
    ];
  }

  Map<String, String> textosPorClave(String campo) => _mapa(campo, _texto);

  Map<String, int> enterosPorClave(String campo) => _mapa(campo, _entero);

  Map<String, double> numerosPorClave(String campo) => _mapa(campo, _numero);

  T _exigir<T extends Object>(String campo) {
    final valor = _json[campo];
    if (valor == null) throw FormatException('Falta $ruta.$campo.');
    return _como<T>(valor, '$ruta.$campo');
  }

  T? _opcional<T extends Object>(String campo) {
    final valor = _json[campo];
    return valor == null ? null : _como<T>(valor, '$ruta.$campo');
  }

  Map<String, V> _mapa<V>(
    String campo,
    V Function(Object? valor, String ubicacion) convertir,
  ) {
    final mapa = _exigir<Map<String, Object?>>(campo);
    return {
      for (final entrada in mapa.entries)
        entrada.key: convertir(entrada.value, '$ruta.$campo.${entrada.key}'),
    };
  }

  DateTime _fecha(String campo, String valor) {
    final fecha = DateTime.tryParse(valor);
    if (fecha == null) {
      throw FormatException('$ruta.$campo no es una fecha: $valor.');
    }
    return fecha;
  }
}

T _como<T>(Object? valor, String ubicacion) {
  if (valor is T) return valor;
  throw FormatException('$ubicacion no es del tipo esperado.');
}

String _texto(Object? valor, String ubicacion) =>
    _como<String>(valor, ubicacion);

int _entero(Object? valor, String ubicacion) => _como<int>(valor, ubicacion);

double _numero(Object? valor, String ubicacion) =>
    _como<num>(valor, ubicacion).toDouble();

/// Lee el cuerpo de [respuesta] con [leer].
///
/// Si el cuerpo no tiene la forma del contrato, lanza [ErrorApi] con motivo
/// `respuestaInvalida` y el `trace_id` de la llamada, igual que cualquier
/// otro fallo del cliente HTTP: la pantalla solo maneja [ErrorApi].
T leerRespuesta<T>(RespuestaApi respuesta, T Function(LectorJson json) leer) {
  try {
    return leer(LectorJson.de(respuesta.json));
  } on FormatException catch (error) {
    throw ErrorApi(
      Problema(
        status: respuesta.status,
        title: 'Respuesta inesperada',
        detail: error.message,
        traceId: respuesta.traceId,
      ),
      motivo: MotivoError.respuestaInvalida,
    );
  }
}

/// [fecha] como `AAAA-MM-DD`, el formato de los parámetros de fecha.
String fechaIso(DateTime fecha) {
  final anio = fecha.year.toString().padLeft(4, '0');
  final mes = fecha.month.toString().padLeft(2, '0');
  final dia = fecha.day.toString().padLeft(2, '0');
  return '$anio-$mes-$dia';
}
