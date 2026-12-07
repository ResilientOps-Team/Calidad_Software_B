/// Ciudadano del padrón con el linaje de sus fuentes (CU-02).
///
/// Modelo del esquema `Ciudadano` de
/// `services/padron-ciudadano/api/openapi.yaml`.
library;

final RegExp _formatoDni = RegExp(r'^[0-9]{8}$');

/// `true` si [dni] tiene exactamente 8 dígitos, como exige el padrón.
bool esDniValido(String dni) => _formatoDni.hasMatch(dni);

/// Registro de una fuente que se asoció al ciudadano: un paso de su linaje.
class RegistroFuente {
  const RegistroFuente({
    required this.id,
    required this.fuente,
    required this.codigoOrigen,
    required this.importacionId,
    required this.fechaImportacion,
    this.datos = const {},
  });

  final String id;

  /// Ministerio del que vino el registro: `MINAGRI`, `MINSA` o `PRODUCE`.
  final String fuente;

  /// Identificador del registro en la fuente, por ejemplo `MINAGRI-0000001`.
  final String codigoOrigen;

  final String importacionId;
  final DateTime fechaImportacion;

  /// Datos crudos de la fila, tal como vinieron en el CSV.
  final Map<String, String> datos;
}

/// Persona consolidada del padrón.
class Ciudadano {
  const Ciudadano({
    required this.id,
    required this.nombres,
    required this.apellidoPaterno,
    required this.fuentes,
    required this.creadoEn,
    this.dni,
    this.apellidoMaterno,
    this.fechaNacimiento,
    this.ubigeo,
  });

  final String id;
  final String? dni;
  final String nombres;
  final String apellidoPaterno;
  final String? apellidoMaterno;
  final DateTime? fechaNacimiento;

  /// Código INEI de 6 dígitos del domicilio, si alguna fuente lo trae.
  final String? ubigeo;

  /// Linaje: un registro por cada fila de fuente que se asoció a la persona.
  final List<RegistroFuente> fuentes;

  final DateTime creadoEn;

  /// Nombres y apellidos separados por un espacio.
  String get nombreCompleto {
    final materno = apellidoMaterno;
    return [nombres, apellidoPaterno, if (materno != null) materno].join(' ');
  }

  /// Fuentes distintas que aportaron datos, en orden alfabético.
  List<String> get fuentesDistintas =>
      {for (final registro in fuentes) registro.fuente}.toList()..sort();
}
