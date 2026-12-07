/// Campañas de notificación (G4) a través del gateway.
library;

import 'package:app_tablero/src/api/lector_json.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/campana.dart';
import 'package:ated_chasis/ated_chasis.dart';

/// Código de cada estado en la API (`EstadoCampana` del contrato).
const Map<EstadoCampana, String> codigosEstado = {
  EstadoCampana.borrador: 'borrador',
  EstadoCampana.enCola: 'en_cola',
  EstadoCampana.enviando: 'enviando',
  EstadoCampana.enEspera: 'en_espera',
  EstadoCampana.completada: 'completada',
  EstadoCampana.fallida: 'fallida',
};

class RepositorioCampanasHttp implements RepositorioCampanas {
  RepositorioCampanasHttp(this._cliente);

  final ClienteAted _cliente;

  /// `POST /api/v1/campanas`. El cliente HTTP nunca reintenta un `POST`, así
  /// que una campaña no se crea dos veces.
  @override
  Future<Campana> crear(NuevaCampana campana) async {
    final respuesta = await _cliente.post(
      '/api/v1/campanas',
      cuerpo: campanaAJson(campana),
    );
    return leerRespuesta<Campana>(respuesta, campanaDesdeJson);
  }

  /// `GET /api/v1/campanas/{campana_id}`.
  @override
  Future<Campana> obtener(String id) async {
    final ruta = '/api/v1/campanas/${Uri.encodeComponent(id)}';
    final respuesta = await _cliente.get(ruta);
    return leerRespuesta<Campana>(respuesta, campanaDesdeJson);
  }
}

/// Esquema `CampanaCrear` del contrato de notificaciones.
Map<String, Object?> campanaAJson(NuevaCampana campana) => {
      'nombre': campana.nombre,
      'plantilla': campana.plantilla,
      'criterios': {
        'cultivo': campana.criterios.cultivo,
        'regiones': campana.criterios.regiones,
      },
    };

/// Esquema `CampanaRespuesta` del contrato de notificaciones.
Campana campanaDesdeJson(LectorJson json) {
  final codigo = json.texto('estado');
  EstadoCampana? estado;
  for (final entrada in codigosEstado.entries) {
    if (entrada.value == codigo) estado = entrada.key;
  }
  if (estado == null) {
    throw FormatException('Estado de campaña desconocido: $codigo.');
  }
  return Campana(
    id: json.texto('id'),
    nombre: json.texto('nombre'),
    estado: estado,
    total: json.entero('total'),
    enviados: json.entero('enviados'),
    fallidos: json.entero('fallidos'),
    mensajesPorSegundo: json.numero('mensajes_por_segundo'),
    traceId: json.textoOpcional('trace_id'),
  );
}
