import 'package:material_ui/material_ui.dart';

/// Pantalla planificada del tablero y el caso de uso que cubre.
class ModuloTablero {
  const ModuloTablero({
    required this.titulo,
    required this.casoDeUso,
    required this.descripcion,
    required this.icono,
  });

  final String titulo;
  final String casoDeUso;
  final String descripcion;
  final IconData icono;
}

/// Pantallas de `docs/proyecto/05-tareas/g5-app-tablero.md`.
/// Cada una se conecta a su servicio real en APP-08.
const modulosTablero = <ModuloTablero>[
  ModuloTablero(
    titulo: 'Padrón',
    casoDeUso: 'CU-02',
    descripcion: 'Búsqueda por DNI y linaje de fuentes',
    icono: Icons.badge_outlined,
  ),
  ModuloTablero(
    titulo: 'Calidad de datos',
    casoDeUso: 'CU-03',
    descripcion: 'Duplicados, inconsistencias y completitud',
    icono: Icons.fact_check_outlined,
  ),
  ModuloTablero(
    titulo: 'Indicadores',
    casoDeUso: 'CU-05',
    descripcion: 'Por región, provincia y distrito',
    icono: Icons.bar_chart_outlined,
  ),
  ModuloTablero(
    titulo: 'Campañas',
    casoDeUso: 'CU-06',
    descripcion: 'Crear una campaña y ver su avance en vivo',
    icono: Icons.campaign_outlined,
  ),
  ModuloTablero(
    titulo: 'Estado de la plataforma',
    casoDeUso: 'CU-07',
    descripcion: 'Servicios, nodos de la base de datos y SLOs',
    icono: Icons.monitor_heart_outlined,
  ),
];
