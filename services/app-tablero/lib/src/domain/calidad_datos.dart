/// Reporte de calidad de datos del padrón (CU-03).
///
/// Modelo del esquema `ReporteCalidadDatos` de
/// `services/padron-ciudadano/api/openapi.yaml`.
library;

/// Registros y completitud que aportó una fuente.
class CalidadPorFuente {
  const CalidadPorFuente({
    required this.fuente,
    required this.registros,
    required this.completitud,
  });

  final String fuente;
  final int registros;

  /// Porcentaje de 0 a 100.
  final double completitud;
}

class ReporteCalidadDatos {
  const ReporteCalidadDatos({
    required this.generadoEn,
    required this.registrosImportados,
    required this.ciudadanosUnicos,
    required this.duplicados,
    required this.inconsistencias,
    required this.completitud,
    required this.importacionesPendientes,
    this.inconsistenciasPorTipo = const {},
    this.completitudPorCampo = const {},
    this.porFuente = const [],
  });

  final DateTime generadoEn;

  /// Registros de fuente guardados, de todas las importaciones.
  final int registrosImportados;

  /// Personas distintas después de consolidar.
  final int ciudadanosUnicos;

  /// Registros fusionados en una persona que ya existía.
  final int duplicados;

  /// Total de registros con alguna inconsistencia.
  final int inconsistencias;

  /// Cantidad de registros por tipo de inconsistencia. El contrato no fija
  /// las claves (observación C-01 de `api/revision-contratos.md`).
  final Map<String, int> inconsistenciasPorTipo;

  /// Porcentaje de 0 a 100 de campos de identidad con valor.
  final double completitud;

  /// Porcentaje de 0 a 100 de registros con valor, por campo.
  final Map<String, double> completitudPorCampo;

  final List<CalidadPorFuente> porFuente;

  /// Importaciones a la espera de que el motor responda.
  final int importacionesPendientes;

  /// Duplicados como porcentaje de los registros importados; 0 si no hay
  /// registros.
  double get porcentajeDuplicados {
    if (registrosImportados <= 0) return 0;
    return 100 * duplicados / registrosImportados;
  }

  /// Tipos de inconsistencia de mayor a menor cantidad; a igual cantidad, en
  /// orden alfabético.
  List<MapEntry<String, int>> get inconsistenciasOrdenadas =>
      _ordenar(inconsistenciasPorTipo, mayorPrimero: true);

  /// Campos de menor a mayor completitud: primero los que más faltan.
  List<MapEntry<String, double>> get camposMenosCompletos =>
      _ordenar(completitudPorCampo, mayorPrimero: false);
}

List<MapEntry<String, V>> _ordenar<V extends num>(
  Map<String, V> mapa, {
  required bool mayorPrimero,
}) {
  return mapa.entries.toList()
    ..sort((a, b) {
      final porValor = mayorPrimero
          ? b.value.compareTo(a.value)
          : a.value.compareTo(b.value);
      return porValor != 0 ? porValor : a.key.compareTo(b.key);
    });
}
