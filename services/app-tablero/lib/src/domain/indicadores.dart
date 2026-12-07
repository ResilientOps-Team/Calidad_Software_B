/// Indicadores de eventos por región, provincia o distrito (CU-05).
///
/// Modelo del esquema `IndicadoresRespuesta` de
/// `services/eventos-trazabilidad/api/openapi.yaml`.
library;

/// Nivel de agregación geográfica. Su nombre es el valor del parámetro
/// `nivel` de la API.
enum NivelGeografico { region, provincia, distrito }

/// Eventos registrados en un ubigeo.
class Indicador {
  const Indicador({
    required this.codigo,
    required this.nombre,
    required this.totalEventos,
    this.porTipo = const {},
    this.porTurno = const {},
  });

  /// Código de ubigeo: 2, 4 o 6 dígitos según el nivel.
  final String codigo;
  final String nombre;
  final int totalEventos;

  /// Total por tipo de evento (`vacunacion`, `atencion_medica`, ...).
  final Map<String, int> porTipo;

  /// Total por turno (`manana`, `tarde`, `noche`).
  final Map<String, int> porTurno;

  /// `true` si este ubigeo está dentro del ubigeo [padre]. Por ejemplo, la
  /// provincia `1301` está dentro de la región `13`.
  bool estaDentroDe(String padre) => codigo.startsWith(padre);
}

/// Indicadores de un nivel geográfico.
class Indicadores {
  const Indicadores({
    required this.nivel,
    required this.indicadores,
    this.desde,
  });

  final NivelGeografico nivel;

  /// Fecha mínima de los eventos contados; `null` si son todos.
  final DateTime? desde;

  final List<Indicador> indicadores;

  /// Suma de los eventos de todos los ubigeos.
  int get totalEventos =>
      indicadores.fold(0, (suma, indicador) => suma + indicador.totalEventos);

  /// Solo los ubigeos dentro de [padre].
  ///
  /// La API todavía no filtra por nivel superior, así que la app filtra por
  /// el prefijo del ubigeo (observación C-05 de `api/revision-contratos.md`).
  Indicadores dentroDe(String padre) => Indicadores(
        nivel: nivel,
        desde: desde,
        indicadores: [
          for (final indicador in indicadores)
            if (indicador.estaDentroDe(padre)) indicador,
        ],
      );

  /// De mayor a menor cantidad de eventos; a igual cantidad, por nombre.
  List<Indicador> get ordenadosPorTotal => [...indicadores]..sort((a, b) {
      final porTotal = b.totalEventos.compareTo(a.totalEventos);
      return porTotal != 0 ? porTotal : a.nombre.compareTo(b.nombre);
    });
}
