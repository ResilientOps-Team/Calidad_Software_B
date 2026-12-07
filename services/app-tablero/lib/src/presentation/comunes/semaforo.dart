import 'package:app_tablero/src/domain/semaforo.dart';
import 'package:material_ui/material_ui.dart';

/// Nombre del [semaforo] para mostrar en pantalla; `Sin datos` si es `null`.
String nombreSemaforo(EstadoSemaforo? semaforo) {
  if (semaforo == null) return 'Sin datos';
  return switch (semaforo) {
    EstadoSemaforo.verde => 'Verde',
    EstadoSemaforo.ambar => 'Ámbar',
    EstadoSemaforo.rojo => 'Rojo',
  };
}

/// Ícono de color del [semaforo]. Es decorativo: junto a él va siempre
/// [nombreSemaforo], para no depender solo del color.
class IconoSemaforo extends StatelessWidget {
  const IconoSemaforo(this.semaforo, {super.key});

  /// `null` si no hay datos.
  final EstadoSemaforo? semaforo;

  @override
  Widget build(BuildContext context) {
    return Icon(_icono(semaforo), color: _color(semaforo));
  }
}

IconData _icono(EstadoSemaforo? semaforo) {
  if (semaforo == null) return Icons.help_outline;
  return switch (semaforo) {
    EstadoSemaforo.verde => Icons.check_circle,
    EstadoSemaforo.ambar => Icons.warning_amber_rounded,
    EstadoSemaforo.rojo => Icons.error,
  };
}

Color _color(EstadoSemaforo? semaforo) {
  if (semaforo == null) return Colors.grey.shade600;
  return switch (semaforo) {
    EstadoSemaforo.verde => Colors.green.shade700,
    EstadoSemaforo.ambar => Colors.amber.shade800,
    EstadoSemaforo.rojo => Colors.red.shade700,
  };
}
