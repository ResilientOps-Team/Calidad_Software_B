/// Lo que la app tablero espera de cada servicio que consume (APP-10).
///
/// Cada interacción usa un repositorio real de la app contra un cliente HTTP
/// que graba la petición y devuelve la respuesta de la interacción. La prueba
/// de contrato valida las dos contra el `openapi.yaml` del proveedor.
library;

import 'dart:convert';

import 'package:app_tablero/src/api/repositorio_campanas_http.dart';
import 'package:app_tablero/src/api/repositorio_indicadores_http.dart';
import 'package:app_tablero/src/api/repositorio_padron_http.dart';
import 'package:app_tablero/src/domain/campana.dart';
import 'package:app_tablero/src/domain/indicadores.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';

const String _traceId = '4bf92f3577b34da6a3ce929d0e0e4736';
const String _campanaId = '7c9e6679-7425-40de-944b-e07fc1f90ae7';

/// Usa la app con [cliente] y comprueba lo que devuelve.
typedef UsoDeLaApp = Future<void> Function(ClienteAted cliente);

/// Una operación de un proveedor, tal como la usa la app.
class Interaccion {
  Interaccion({
    required this.proveedor,
    required this.descripcion,
    required this.status,
    required this.respuesta,
    required this.usar,
    this.tipoContenido = 'application/json',
  });

  /// Carpeta del proveedor en `services/`.
  final String proveedor;

  final String descripcion;
  final int status;
  final String tipoContenido;

  /// Cuerpo que la app espera recibir.
  final Map<String, Object?> respuesta;

  final UsoDeLaApp usar;
}

/// Petición que la app envió al cliente HTTP.
class PeticionGrabada {
  PeticionGrabada(
    this.metodo,
    this.ruta, {
    this.consulta = const {},
    this.cuerpo,
  });

  final String metodo;
  final String ruta;
  final Map<String, String> consulta;
  final Object? cuerpo;
}

/// Cliente HTTP que graba las peticiones y responde con la interacción.
///
/// Un código 4xx o 5xx se lanza como `ErrorApi`, igual que `ClienteAted`.
class ClienteGrabador extends Fake implements ClienteAted {
  ClienteGrabador(this._interaccion);

  final Interaccion _interaccion;

  final List<PeticionGrabada> peticiones = [];

  @override
  Future<RespuestaApi> get(
    String ruta, {
    Map<String, String>? consulta,
    Traza? traza,
  }) =>
      _responder(PeticionGrabada('GET', ruta, consulta: consulta ?? const {}));

  @override
  Future<RespuestaApi> post(String ruta, {Object? cuerpo, Traza? traza}) =>
      _responder(PeticionGrabada('POST', ruta, cuerpo: cuerpo));

  Future<RespuestaApi> _responder(PeticionGrabada peticion) async {
    peticiones.add(peticion);
    final cuerpo = jsonDecode(jsonEncode(_interaccion.respuesta));
    final status = _interaccion.status;
    if (status >= 400) {
      throw ErrorApi(
        Problema.desdeJson(
          cuerpo as Map<String, Object?>,
          status: status,
          traceId: _traceId,
        ),
      );
    }
    return RespuestaApi(status: status, json: cuerpo, traceId: _traceId);
  }
}

/// Esquema `Ciudadano` del padrón, con todos sus campos.
const Map<String, Object?> ciudadanoCompleto = {
  'id': '6f1d2c3b-0a4e-4b7f-9c1d-2e3f4a5b6c7d',
  'dni': '00000001',
  'nombres': 'ROSA ELENA',
  'apellido_paterno': 'QUISPE',
  'apellido_materno': 'MAMANI',
  'fecha_nacimiento': '1980-05-17',
  'ubigeo': '130101',
  'fuentes': [
    {
      'id': 'a1b2c3d4-0000-4000-8000-000000000001',
      'fuente': 'MINAGRI',
      'codigo_origen': 'MINAGRI-0000001',
      'importacion_id': 'b1b2c3d4-0000-4000-8000-000000000001',
      'fecha_importacion': '2026-11-30T15:00:00Z',
      'datos': {'dni': '00000001', 'cultivo': 'fresa'},
    },
    {
      'id': 'a1b2c3d4-0000-4000-8000-000000000002',
      'fuente': 'MINSA',
      'codigo_origen': 'MINSA-0000042',
      'importacion_id': 'b1b2c3d4-0000-4000-8000-000000000002',
      'fecha_importacion': '2026-12-01T09:30:00Z',
      'datos': <String, Object?>{},
    },
  ],
  'creado_en': '2026-11-30T15:00:05Z',
};

/// Un ciudadano que solo tiene los campos obligatorios.
const Map<String, Object?> ciudadanoMinimo = {
  'id': '6f1d2c3b-0a4e-4b7f-9c1d-2e3f4a5b6c7e',
  'dni': null,
  'nombres': 'JUAN',
  'apellido_paterno': 'PEREZ',
  'apellido_materno': null,
  'fecha_nacimiento': null,
  'ubigeo': null,
  'fuentes': [
    {
      'id': 'a1b2c3d4-0000-4000-8000-000000000003',
      'fuente': 'PRODUCE',
      'codigo_origen': 'PRODUCE-0000007',
      'importacion_id': 'b1b2c3d4-0000-4000-8000-000000000003',
      'fecha_importacion': '2026-12-02T10:00:00Z',
      'datos': {'nombres': 'JUAN'},
    },
  ],
  'creado_en': '2026-12-02T10:00:01Z',
};

/// Esquema `ReporteCalidadDatos` del padrón.
const Map<String, Object?> reporteCalidad = {
  'generado_en': '2026-12-07T08:00:00Z',
  'registros_importados': 1000,
  'ciudadanos_unicos': 750,
  'duplicados': 250,
  'inconsistencias': {
    'total': 12,
    'por_tipo': {'dni_invalido': 4, 'fecha_invalida': 8},
  },
  'completitud': 87.5,
  'completitud_por_campo': {'dni': 99, 'ubigeo': 40.5},
  'por_fuente': [
    {'fuente': 'MINAGRI', 'registros': 600, 'completitud': 90},
    {'fuente': 'MINSA', 'registros': 400, 'completitud': 83.75},
  ],
  'importaciones_pendientes': 1,
};

/// Esquema `IndicadoresRespuesta` de eventos, por provincia.
const Map<String, Object?> indicadoresProvincia = {
  'nivel': 'provincia',
  'desde': '2026-11-01',
  'indicadores': [
    {
      'codigo': '2101',
      'nombre': 'PUNO',
      'total_eventos': 30,
      'por_tipo': {'vacunacion': 20, 'atencion_medica': 10},
      'por_turno': {'manana': 18, 'tarde': 9, 'noche': 3},
    },
  ],
};

/// Esquema `CampanaRespuesta` de notificaciones.
Map<String, Object?> campana({
  String estado = 'en_cola',
  int enviados = 0,
  Object? traceId = _traceId,
}) =>
    {
      'id': _campanaId,
      'nombre': 'Fresas para Japón',
      'estado': estado,
      'total': 300000,
      'enviados': enviados,
      'fallidos': 0,
      'mensajes_por_segundo': 0,
      'trace_id': traceId,
    };

/// Todas las operaciones de los proveedores que usa la app.
final List<Interaccion> interacciones = [
  Interaccion(
    proveedor: 'padron-ciudadano',
    descripcion: 'CU-02: busca un ciudadano por DNI y lee su linaje',
    status: 200,
    respuesta: ciudadanoCompleto,
    usar: (cliente) async {
      final ciudadano =
          await RepositorioPadronHttp(cliente).buscarPorDni('00000001');
      expect(ciudadano?.fuentesDistintas, ['MINAGRI', 'MINSA']);
    },
  ),
  Interaccion(
    proveedor: 'padron-ciudadano',
    descripcion: 'CU-02: un ciudadano sin DNI ni campos opcionales',
    status: 200,
    respuesta: ciudadanoMinimo,
    usar: (cliente) async {
      final ciudadano =
          await RepositorioPadronHttp(cliente).buscarPorDni('00000002');
      expect(ciudadano?.nombreCompleto, 'JUAN PEREZ');
    },
  ),
  Interaccion(
    proveedor: 'padron-ciudadano',
    descripcion: 'CU-02: un DNI que no está en el padrón (404)',
    status: 404,
    tipoContenido: 'application/problem+json',
    respuesta: {
      'type': 'about:blank',
      'title': 'Not Found',
      'status': 404,
      'detail': 'No existe un ciudadano con ese DNI.',
      'trace_id': _traceId,
    },
    usar: (cliente) async {
      final ciudadano =
          await RepositorioPadronHttp(cliente).buscarPorDni('99999999');
      expect(ciudadano, isNull);
    },
  ),
  Interaccion(
    proveedor: 'padron-ciudadano',
    descripcion: 'CU-03: lee el reporte de calidad de datos',
    status: 200,
    respuesta: reporteCalidad,
    usar: (cliente) async {
      final reporte = await RepositorioPadronHttp(cliente).calidadDatos();
      expect(reporte.porcentajeDuplicados, 25);
    },
  ),
  Interaccion(
    proveedor: 'eventos-trazabilidad',
    descripcion: 'CU-05: indicadores por provincia desde una fecha',
    status: 200,
    respuesta: indicadoresProvincia,
    usar: (cliente) async {
      final indicadores = await RepositorioIndicadoresHttp(cliente).obtener(
        nivel: NivelGeografico.provincia,
        desde: DateTime(2026, 11),
      );
      expect(indicadores.totalEventos, 30);
    },
  ),
  Interaccion(
    proveedor: 'eventos-trazabilidad',
    descripcion: 'CU-05: indicadores por región, sin fecha',
    status: 200,
    respuesta: {
      'nivel': 'region',
      'desde': null,
      'indicadores': [
        {
          'codigo': '21',
          'nombre': 'PUNO',
          'total_eventos': 5,
          'por_tipo': {'vacunacion': 5},
          'por_turno': {'noche': 5},
        },
      ],
    },
    usar: (cliente) async {
      final indicadores = await RepositorioIndicadoresHttp(cliente).obtener();
      expect(indicadores.desde, isNull);
    },
  ),
  Interaccion(
    proveedor: 'notificaciones',
    descripcion: 'CU-06: crea la campaña "Fresas para Japón"',
    status: 201,
    respuesta: campana(),
    usar: (cliente) async {
      final creada = await RepositorioCampanasHttp(cliente).crear(
        const NuevaCampana(
          nombre: 'Fresas para Japón',
          plantilla: 'Estimado productor, su lote de fresa fue seleccionado.',
          criterios: CriteriosSegmentacion(
            cultivo: 'fresa',
            regiones: ['LA LIBERTAD', 'AREQUIPA'],
          ),
        ),
      );
      expect(creada.estado, EstadoCampana.enCola);
    },
  ),
  Interaccion(
    proveedor: 'notificaciones',
    descripcion: 'CU-06: consulta el avance de una campaña',
    status: 200,
    respuesta: campana(estado: 'enviando', enviados: 150000, traceId: null),
    usar: (cliente) async {
      final actual = await RepositorioCampanasHttp(cliente).obtener(_campanaId);
      expect(actual.avance, 0.5);
    },
  ),
  Interaccion(
    proveedor: 'notificaciones',
    descripcion: 'CU-06: una campaña que no existe (404)',
    status: 404,
    tipoContenido: 'application/problem+json',
    respuesta: {
      'type': 'about:blank',
      'title': 'Not Found',
      'status': 404,
      'detail': 'No existe la campaña.',
      'trace_id': _traceId,
    },
    usar: (cliente) async {
      await expectLater(
        RepositorioCampanasHttp(cliente).obtener(_campanaId),
        throwsA(
          isA<ErrorApi>().having((e) => e.problema.status, 'status', 404),
        ),
      );
    },
  ),
];
