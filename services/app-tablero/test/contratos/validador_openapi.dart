/// Valida peticiones y respuestas contra un contrato OpenAPI 3.1 (APP-10).
///
/// Aplica las palabras clave de JSON Schema que usan los contratos que
/// consume la app. Una palabra clave que no conoce (`allOf`, `anyOf`, `not`,
/// ...) es un error, para que la prueba nunca pase en silencio.
library;

import 'dart:convert';
import 'dart:io';

import 'package:yaml/yaml.dart';

/// Palabras clave que solo documentan y no cambian la validación.
const Set<String> _anotaciones = {
  'description',
  'title',
  'examples',
  'example',
  'default',
  'deprecated',
  'readOnly',
  'writeOnly',
};

/// Palabras clave que el validador aplica.
const Set<String> _soportadas = {
  r'$ref',
  'type',
  'nullable',
  'enum',
  'oneOf',
  'pattern',
  'format',
  'minLength',
  'maxLength',
  'minimum',
  'maximum',
  'minItems',
  'maxItems',
  'items',
  'required',
  'properties',
  'additionalProperties',
};

final RegExp _uuid = RegExp(
  r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-'
  r'[0-9a-fA-F]{12}$',
);

final RegExp _fecha = RegExp(r'^\d{4}-\d{2}-\d{2}$');

/// Contrato `openapi.yaml` de un servicio.
class ContratoOpenApi {
  ContratoOpenApi(this.nombre, this._documento);

  /// Lee `services/<servicio>/api/openapi.yaml`. Las pruebas corren desde
  /// `services/app-tablero`, así que el contrato está en `../<servicio>`.
  factory ContratoOpenApi.deServicio(String servicio) {
    final texto = File('../$servicio/api/openapi.yaml').readAsStringSync();
    final documento = _aJson(loadYaml(texto));
    return ContratoOpenApi(servicio, _objeto(documento, servicio));
  }

  /// Nombre del servicio, para los mensajes.
  final String nombre;

  final Map<String, Object?> _documento;

  /// Errores de la petición que la app envió; vacío si cumple el contrato.
  ///
  /// [ruta] es la ruta real, sin la consulta. Revisa los parámetros de ruta y
  /// de consulta y el cuerpo JSON; las cabeceras no.
  List<String> validarPeticion({
    required String metodo,
    required String ruta,
    Map<String, String> consulta = const {},
    Object? cuerpo,
  }) {
    final operacion = _operacion(metodo, ruta);
    final errores = <String>[];
    final parametros = [
      for (final parametro in _lista(operacion.datos['parameters']))
        _resolver(_objeto(parametro, 'parameters')),
    ];
    for (final parametro in parametros) {
      // Las cabeceras (traceparent, Authorization) las pone ated_chasis y se
      // prueban en chassis/libs/dart.
      if (parametro['in'] != 'path' && parametro['in'] != 'query') continue;
      final nombreParametro = parametro['name'].toString();
      final enRuta = parametro['in'] == 'path';
      final valor = enRuta
          ? operacion.parametrosRuta[nombreParametro]
          : consulta[nombreParametro];
      if (valor == null) {
        if (enRuta || parametro['required'] == true) {
          errores.add('Falta el parámetro $nombreParametro.');
        }
        continue;
      }
      final esquema = _resolver(_objeto(parametro['schema'], nombreParametro));
      _validar(
        _desdeTexto(valor, esquema),
        esquema,
        enRuta ? 'ruta.$nombreParametro' : 'consulta.$nombreParametro',
        errores,
      );
    }
    final enConsulta = {
      for (final parametro in parametros)
        if (parametro['in'] == 'query') parametro['name'],
    };
    for (final nombreParametro in consulta.keys) {
      if (!enConsulta.contains(nombreParametro)) {
        errores.add('El contrato no define el parámetro $nombreParametro.');
      }
    }
    final contratoCuerpo = operacion.datos['requestBody'];
    if (cuerpo != null) {
      if (contratoCuerpo == null) {
        errores.add('${operacion.plantilla} no recibe cuerpo.');
      } else {
        final esquema = _esquemaDe(
          _resolver(_objeto(contratoCuerpo, 'requestBody')),
          'application/json',
        );
        if (esquema == null) {
          errores.add('${operacion.plantilla} no recibe JSON.');
        } else {
          _validar(_comoJson(cuerpo), esquema, 'cuerpo', errores);
        }
      }
    }
    return errores;
  }

  /// Errores de la respuesta que la app espera; vacío si cumple el contrato.
  List<String> validarRespuesta({
    required String metodo,
    required String ruta,
    required int status,
    required String tipoContenido,
    required Object? cuerpo,
  }) {
    final operacion = _operacion(metodo, ruta);
    final respuestas = _objeto(operacion.datos['responses'], 'responses');
    final respuesta = respuestas['$status'] ?? respuestas['default'];
    final donde = '$metodo ${operacion.plantilla}';
    if (respuesta == null) {
      return ['$nombre no documenta el código $status en $donde.'];
    }
    final esquema = _esquemaDe(
      _resolver(_objeto(respuesta, '$status')),
      tipoContenido,
    );
    if (esquema == null) {
      return ['$nombre no documenta $tipoContenido para $status en $donde.'];
    }
    final errores = <String>[];
    _validar(_comoJson(cuerpo), esquema, 'respuesta', errores);
    return errores;
  }

  /// Errores de [valor] frente a [esquema]; vacío si lo cumple.
  List<String> validar(Object? valor, Map<String, Object?> esquema) {
    final errores = <String>[];
    _validar(_comoJson(valor), esquema, r'$', errores);
    return errores;
  }

  _Operacion _operacion(String metodo, String ruta) {
    final rutas = _objeto(_documento['paths'], 'paths');
    for (final entrada in rutas.entries) {
      final parametros = _coincidir(entrada.key, ruta);
      if (parametros == null) continue;
      final operacion = _objeto(entrada.value, entrada.key);
      final datos = operacion[metodo.toLowerCase()];
      if (datos == null) break;
      return _Operacion(entrada.key, _objeto(datos, entrada.key), parametros);
    }
    throw StateError('$nombre no tiene la operación $metodo $ruta.');
  }

  Map<String, Object?> _resolver(Map<String, Object?> nodo) {
    var actual = nodo;
    while (actual[r'$ref'] != null) {
      final referencia = actual[r'$ref'].toString();
      if (!referencia.startsWith('#/')) {
        throw StateError('Solo se admiten referencias locales: $referencia.');
      }
      Object? destino = _documento;
      for (final parte in referencia.substring(2).split('/')) {
        destino = _objeto(destino, referencia)[parte];
      }
      actual = _objeto(destino, referencia);
    }
    return actual;
  }

  Map<String, Object?>? _esquemaDe(Map<String, Object?> nodo, String tipo) {
    final contenido = nodo['content'];
    if (contenido == null) return null;
    final medio = _objeto(contenido, 'content')[tipo];
    if (medio == null) return null;
    return _objeto(_objeto(medio, tipo)['schema'], tipo);
  }

  void _validar(
    Object? valor,
    Map<String, Object?> esquemaOriginal,
    String ubicacion,
    List<String> errores,
  ) {
    final esquema = _resolver(esquemaOriginal);
    for (final clave in esquema.keys) {
      if (!_soportadas.contains(clave) && !_anotaciones.contains(clave)) {
        errores.add('$ubicacion: el validador no soporta "$clave".');
      }
    }
    if (valor == null && esquema['nullable'] == true) return;
    final opciones = esquema['oneOf'];
    if (opciones != null) {
      var cumplidas = 0;
      for (final opcion in _lista(opciones)) {
        final erroresOpcion = <String>[];
        _validar(valor, _objeto(opcion, 'oneOf'), ubicacion, erroresOpcion);
        if (erroresOpcion.isEmpty) cumplidas++;
      }
      if (cumplidas != 1) {
        errores.add('$ubicacion: cumple $cumplidas opciones de oneOf.');
      }
    }
    final tipo = esquema['type'];
    if (tipo != null) {
      final tipos = tipo is List ? List<Object?>.of(tipo) : <Object?>[tipo];
      if (!tipos.any((t) => _esDelTipo(valor, t.toString()))) {
        errores.add('$ubicacion: se esperaba ${tipos.join(' o ')}.');
        return;
      }
    }
    final permitidos = esquema['enum'];
    if (permitidos is List && !permitidos.contains(valor)) {
      errores.add('$ubicacion: "$valor" no está en $permitidos.');
    }
    if (valor is String) _validarTexto(valor, esquema, ubicacion, errores);
    if (valor is num) _validarNumero(valor, esquema, ubicacion, errores);
    if (valor is List) _validarLista(valor, esquema, ubicacion, errores);
    if (valor is Map<String, Object?>) {
      _validarObjeto(valor, esquema, ubicacion, errores);
    }
  }

  void _validarTexto(
    String valor,
    Map<String, Object?> esquema,
    String ubicacion,
    List<String> errores,
  ) {
    final largo = valor.runes.length;
    final minimo = esquema['minLength'];
    if (minimo is int && largo < minimo) {
      errores.add('$ubicacion: tiene menos de $minimo caracteres.');
    }
    final maximo = esquema['maxLength'];
    if (maximo is int && largo > maximo) {
      errores.add('$ubicacion: tiene más de $maximo caracteres.');
    }
    final patron = esquema['pattern'];
    if (patron is String && !RegExp(patron).hasMatch(valor)) {
      errores.add('$ubicacion: "$valor" no cumple el patrón $patron.');
    }
    final formato = esquema['format'];
    if (formato != null && !_cumpleFormato(valor, formato.toString())) {
      errores.add('$ubicacion: "$valor" no tiene el formato $formato.');
    }
  }

  void _validarNumero(
    num valor,
    Map<String, Object?> esquema,
    String ubicacion,
    List<String> errores,
  ) {
    final minimo = esquema['minimum'];
    if (minimo is num && valor < minimo) {
      errores.add('$ubicacion: $valor es menor que $minimo.');
    }
    final maximo = esquema['maximum'];
    if (maximo is num && valor > maximo) {
      errores.add('$ubicacion: $valor es mayor que $maximo.');
    }
  }

  void _validarLista(
    List<Object?> valor,
    Map<String, Object?> esquema,
    String ubicacion,
    List<String> errores,
  ) {
    final minimo = esquema['minItems'];
    if (minimo is int && valor.length < minimo) {
      errores.add('$ubicacion: tiene menos de $minimo elementos.');
    }
    final maximo = esquema['maxItems'];
    if (maximo is int && valor.length > maximo) {
      errores.add('$ubicacion: tiene más de $maximo elementos.');
    }
    final elementos = esquema['items'];
    if (elementos == null) return;
    for (var i = 0; i < valor.length; i++) {
      _validar(
        valor[i],
        _objeto(elementos, 'items'),
        '$ubicacion[$i]',
        errores,
      );
    }
  }

  void _validarObjeto(
    Map<String, Object?> valor,
    Map<String, Object?> esquema,
    String ubicacion,
    List<String> errores,
  ) {
    for (final campo in _lista(esquema['required'])) {
      if (!valor.containsKey(campo)) errores.add('Falta $ubicacion.$campo.');
    }
    final propiedades = esquema['properties'] == null
        ? const <String, Object?>{}
        : _objeto(esquema['properties'], 'properties');
    final adicionales = esquema['additionalProperties'];
    for (final entrada in valor.entries) {
      final donde = '$ubicacion.${entrada.key}';
      final propiedad = propiedades[entrada.key];
      if (propiedad != null) {
        _validar(entrada.value, _objeto(propiedad, donde), donde, errores);
      } else if (adicionales == false) {
        errores.add('$donde: el contrato no define este campo.');
      } else if (adicionales is Map) {
        _validar(entrada.value, _objeto(adicionales, donde), donde, errores);
      }
    }
  }
}

class _Operacion {
  _Operacion(this.plantilla, this.datos, this.parametrosRuta);

  /// Ruta tal como está en el contrato, por ejemplo `/api/v1/campanas/{id}`.
  final String plantilla;
  final Map<String, Object?> datos;
  final Map<String, String> parametrosRuta;
}

/// Parámetros de ruta si [ruta] corresponde a [plantilla]; si no, `null`.
Map<String, String>? _coincidir(String plantilla, String ruta) {
  final partesPlantilla = plantilla.split('/');
  final partesRuta = ruta.split('/');
  if (partesPlantilla.length != partesRuta.length) return null;
  final parametros = <String, String>{};
  for (var i = 0; i < partesPlantilla.length; i++) {
    final parte = partesPlantilla[i];
    if (parte.startsWith('{') && parte.endsWith('}')) {
      if (partesRuta[i].isEmpty) return null;
      parametros[parte.substring(1, parte.length - 1)] =
          Uri.decodeComponent(partesRuta[i]);
    } else if (parte != partesRuta[i]) {
      return null;
    }
  }
  return parametros;
}

bool _esDelTipo(Object? valor, String tipo) {
  switch (tipo) {
    case 'null':
      return valor == null;
    case 'boolean':
      return valor is bool;
    case 'integer':
      return valor is int;
    case 'number':
      return valor is num;
    case 'string':
      return valor is String;
    case 'array':
      return valor is List;
    case 'object':
      return valor is Map;
  }
  return false;
}

bool _cumpleFormato(String valor, String formato) {
  switch (formato) {
    case 'uuid':
      return _uuid.hasMatch(valor);
    case 'date':
      return _fecha.hasMatch(valor) && DateTime.tryParse(valor) != null;
    case 'date-time':
      return valor.contains('T') && DateTime.tryParse(valor) != null;
  }
  // Otros formatos (uri-reference, binary, ...) solo documentan.
  return true;
}

/// Un parámetro llega como texto; si el esquema es numérico, se convierte.
Object? _desdeTexto(String valor, Map<String, Object?> esquema) {
  final tipo = esquema['type'];
  if (tipo == 'integer') return int.tryParse(valor) ?? valor;
  if (tipo == 'number') return num.tryParse(valor) ?? valor;
  return valor;
}

/// [valor] con los tipos de `jsonDecode`, como llega por la red.
Object? _comoJson(Object? valor) => jsonDecode(jsonEncode(valor));

/// YAML a JSON: las claves de los mapas pasan a texto (`200` → `"200"`).
Object? _aJson(Object? valor) {
  if (valor is Map) {
    return <String, Object?>{
      for (final entrada in valor.entries)
        '${entrada.key}': _aJson(entrada.value),
    };
  }
  if (valor is List) return [for (final elemento in valor) _aJson(elemento)];
  return valor;
}

Map<String, Object?> _objeto(Object? valor, String donde) {
  if (valor is Map<String, Object?>) return valor;
  throw StateError('El contrato no tiene un objeto en $donde.');
}

List<Object?> _lista(Object? valor) =>
    valor is List<Object?> ? valor : const [];
