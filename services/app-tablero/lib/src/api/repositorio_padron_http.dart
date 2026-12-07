/// Padrón ciudadano (G2) a través del gateway.
library;

import 'package:app_tablero/src/api/lector_json.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/calidad_datos.dart';
import 'package:app_tablero/src/domain/ciudadano.dart';
import 'package:ated_chasis/ated_chasis.dart';

class RepositorioPadronHttp implements RepositorioPadron {
  RepositorioPadronHttp(this._cliente);

  final ClienteAted _cliente;

  /// `GET /api/v1/ciudadanos?dni=`. Un DNI que no tiene 8 dígitos lanza
  /// [ArgumentError] sin llamar a la API.
  @override
  Future<Ciudadano?> buscarPorDni(String dni) async {
    if (!esDniValido(dni)) {
      throw ArgumentError.value(dni, 'dni', 'debe tener 8 dígitos');
    }
    try {
      final respuesta = await _cliente.get(
        '/api/v1/ciudadanos',
        consulta: {'dni': dni},
      );
      return leerRespuesta<Ciudadano>(respuesta, ciudadanoDesdeJson);
    } on ErrorApi catch (error) {
      if (error.motivo == MotivoError.respuesta &&
          error.problema.status == 404) {
        return null;
      }
      rethrow;
    }
  }

  /// `GET /api/v1/calidad-datos`.
  @override
  Future<ReporteCalidadDatos> calidadDatos() async {
    final respuesta = await _cliente.get('/api/v1/calidad-datos');
    return leerRespuesta<ReporteCalidadDatos>(
      respuesta,
      reporteCalidadDesdeJson,
    );
  }
}

/// Esquema `Ciudadano` del contrato del padrón.
Ciudadano ciudadanoDesdeJson(LectorJson json) => Ciudadano(
      id: json.texto('id'),
      dni: json.textoOpcional('dni'),
      nombres: json.texto('nombres'),
      apellidoPaterno: json.texto('apellido_paterno'),
      apellidoMaterno: json.textoOpcional('apellido_materno'),
      fechaNacimiento: json.fechaOpcional('fecha_nacimiento'),
      ubigeo: json.textoOpcional('ubigeo'),
      fuentes: [
        for (final fuente in json.objetos('fuentes'))
          registroFuenteDesdeJson(fuente),
      ],
      creadoEn: json.fecha('creado_en'),
    );

/// Esquema `RegistroFuente` del contrato del padrón.
RegistroFuente registroFuenteDesdeJson(LectorJson json) => RegistroFuente(
      id: json.texto('id'),
      fuente: json.texto('fuente'),
      codigoOrigen: json.texto('codigo_origen'),
      importacionId: json.texto('importacion_id'),
      fechaImportacion: json.fecha('fecha_importacion'),
      datos: json.textosPorClave('datos'),
    );

/// Esquema `ReporteCalidadDatos` del contrato del padrón.
ReporteCalidadDatos reporteCalidadDesdeJson(LectorJson json) {
  final inconsistencias = json.objeto('inconsistencias');
  return ReporteCalidadDatos(
    generadoEn: json.fecha('generado_en'),
    registrosImportados: json.entero('registros_importados'),
    ciudadanosUnicos: json.entero('ciudadanos_unicos'),
    duplicados: json.entero('duplicados'),
    inconsistencias: inconsistencias.entero('total'),
    inconsistenciasPorTipo: inconsistencias.enterosPorClave('por_tipo'),
    completitud: json.numero('completitud'),
    completitudPorCampo: json.numerosPorClave('completitud_por_campo'),
    porFuente: [
      for (final fuente in json.objetos('por_fuente'))
        CalidadPorFuente(
          fuente: fuente.texto('fuente'),
          registros: fuente.entero('registros'),
          completitud: fuente.numero('completitud'),
        ),
    ],
    importacionesPendientes: json.entero('importaciones_pendientes'),
  );
}
