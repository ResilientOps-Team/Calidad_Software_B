/// Indicadores de eventos (G4) a través del gateway.
library;

import 'package:app_tablero/src/api/lector_json.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/indicadores.dart';
import 'package:ated_chasis/ated_chasis.dart';

class RepositorioIndicadoresHttp implements RepositorioIndicadores {
  RepositorioIndicadoresHttp(this._cliente);

  final ClienteAted _cliente;

  /// `GET /api/v1/indicadores?nivel=&desde=`.
  @override
  Future<Indicadores> obtener({
    NivelGeografico nivel = NivelGeografico.region,
    DateTime? desde,
  }) async {
    final respuesta = await _cliente.get(
      '/api/v1/indicadores',
      consulta: {
        'nivel': nivel.name,
        if (desde != null) 'desde': fechaIso(desde),
      },
    );
    return leerRespuesta<Indicadores>(respuesta, indicadoresDesdeJson);
  }
}

/// Esquema `IndicadoresRespuesta` del contrato de eventos.
Indicadores indicadoresDesdeJson(LectorJson json) {
  final codigo = json.texto('nivel');
  final nivel = NivelGeografico.values.asNameMap()[codigo];
  if (nivel == null) {
    throw FormatException('Nivel geográfico desconocido: $codigo.');
  }
  return Indicadores(
    nivel: nivel,
    desde: json.fechaOpcional('desde'),
    indicadores: [
      for (final indicador in json.objetos('indicadores'))
        Indicador(
          codigo: indicador.texto('codigo'),
          nombre: indicador.texto('nombre'),
          totalEventos: indicador.entero('total_eventos'),
          porTipo: indicador.enterosPorClave('por_tipo'),
          porTurno: indicador.enterosPorClave('por_turno'),
        ),
    ],
  );
}
