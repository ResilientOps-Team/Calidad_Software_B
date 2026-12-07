/// Gateway simulado de los escenarios E2E del tablero (APP-11).
///
/// Responde sin red, como lo harían detrás del gateway el emisor de tokens
/// (`POST /auth/token`, PLT-15) y el padrón (`GET /api/v1/ciudadanos`, G2).
/// Las respuestas siguen `services/padron-ciudadano/api/openapi.yaml`, el
/// contrato que validan las pruebas de contrato (APP-10). Cada petición queda
/// guardada para revisar lo que envió el tablero.
library;

import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

/// JWT que entrega el emisor de tokens simulado.
const tokenDePrueba = 'jwt-e2e';

/// Ciudadano del padrón de prueba, con dos registros de fuente.
const Map<String, Object?> rosa = {
  'id': '6f1d2c3b-0a4e-4b7f-9c1d-2e3f4a5b6c7d',
  'dni': '00000001',
  'nombres': 'ROSA ELENA',
  'apellido_paterno': 'QUISPE',
  'apellido_materno': 'MAMANI',
  'fecha_nacimiento': '1980-05-17',
  'ubigeo': '130101',
  'fuentes': [
    {
      'id': '0b6f4a52-8a7c-4c1e-9d0e-6f3a2b1c4d5e',
      'fuente': 'MINAGRI',
      'codigo_origen': 'MINAGRI-0000001',
      'importacion_id': '3c9e1f7a-2b4d-4e6f-8a1b-9c0d2e3f4a5b',
      'fecha_importacion': '2026-11-30T15:00:00Z',
      'datos': {'dni': '00000001', 'nombres': 'ROSA ELENA'},
    },
    {
      'id': '7d2e3f4a-5b6c-4d7e-8f9a-0b1c2d3e4f5a',
      'fuente': 'MINSA',
      'codigo_origen': 'MINSA-0000042',
      'importacion_id': '9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d',
      'fecha_importacion': '2026-12-01T09:30:00Z',
      'datos': {'dni': '00000001', 'ubigeo': '130101'},
    },
  ],
  'creado_en': '2026-11-30T15:00:00Z',
};

/// Cómo responde el padrón a las búsquedas por DNI.
enum EstadoPadron {
  /// Busca en [GatewaySimulado.ciudadanos]: 200 o 404.
  disponible,

  /// 503 en cada intento, como un padrón caído.
  caido,

  /// 401, como un token vencido.
  tokenVencido,
}

/// Cliente HTTP que hace de gateway para la app completa.
class GatewaySimulado {
  /// [latencia] es lo que tarda cada respuesta: la mitad del p95 de 300 ms
  /// que fija el SLO de la búsqueda por DNI.
  GatewaySimulado({this.latencia = const Duration(milliseconds: 150)});

  final Duration latencia;

  /// Ciudadanos del padrón, por DNI.
  final ciudadanos = <String, Map<String, Object?>>{'00000001': rosa};

  /// Cómo responde ahora el padrón; un escenario lo cambia a mitad de camino.
  EstadoPadron padron = EstadoPadron.disponible;

  /// Peticiones recibidas, en orden.
  final peticiones = <http.Request>[];

  /// Cliente para `ClienteAted`: la app no sale a la red.
  late final http.Client cliente = MockClient(_responder);

  /// Peticiones recibidas en [ruta], por ejemplo `/api/v1/ciudadanos`.
  List<http.Request> peticionesA(String ruta) => [
        for (final peticion in peticiones)
          if (peticion.url.path == ruta) peticion,
      ];

  Future<http.Response> _responder(http.Request peticion) async {
    peticiones.add(peticion);
    await Future<void>.delayed(latencia);
    final ruta = peticion.url.path;
    if (peticion.method == 'POST' && ruta == '/auth/token') {
      return _json(200, const {
        'access_token': tokenDePrueba,
        'token_type': 'Bearer',
        'expires_in': 3600,
        'roles': ['operador', 'funcionario', 'autoridad'],
      });
    }
    if (peticion.method == 'GET' && ruta == '/api/v1/ciudadanos') {
      return _ciudadano(peticion);
    }
    return _problema(peticion, 404, 'No encontrado', 'Ruta no simulada.');
  }

  http.Response _ciudadano(http.Request peticion) {
    if (padron == EstadoPadron.caido) {
      return _problema(
        peticion,
        503,
        'Servicio no disponible',
        'El padrón no responde.',
      );
    }
    if (padron == EstadoPadron.tokenVencido) {
      return _problema(peticion, 401, 'No autorizado', 'El token venció.');
    }
    final ciudadano = ciudadanos[peticion.url.queryParameters['dni']];
    if (ciudadano == null) {
      return _problema(
        peticion,
        404,
        'No encontrado',
        'No hay un ciudadano con ese DNI.',
      );
    }
    return _json(200, ciudadano);
  }

  /// Problema RFC 9457 con el `trace_id` del `traceparent` de la petición,
  /// como responden los servicios del sistema.
  http.Response _problema(
    http.Request peticion,
    int status,
    String titulo,
    String detalle,
  ) {
    final partes = (peticion.headers['traceparent'] ?? '').split('-');
    return _json(
      status,
      {
        'type': 'about:blank',
        'title': titulo,
        'status': status,
        'detail': detalle,
        'trace_id': partes.length == 4 ? partes[1] : '',
      },
      tipo: 'application/problem+json',
    );
  }

  /// Cuerpo JSON en UTF-8, como lo envía el gateway.
  http.Response _json(
    int status,
    Map<String, Object?> cuerpo, {
    String tipo = 'application/json',
  }) {
    return http.Response.bytes(
      utf8.encode(jsonEncode(cuerpo)),
      status,
      headers: {'content-type': '$tipo; charset=utf-8'},
    );
  }
}
