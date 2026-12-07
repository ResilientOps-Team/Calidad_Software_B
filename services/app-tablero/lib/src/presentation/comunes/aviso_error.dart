import 'package:app_tablero/src/presentation/comunes/tarjeta_error.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:material_ui/material_ui.dart';

/// Error de la API dentro de una pantalla: la [TarjetaError] con su
/// separación y, si hay [alReintentar], el botón para volver a pedir los
/// datos.
///
/// Reemplaza el bloque que cada pantalla repetía (APP-15).
class AvisoError extends StatelessWidget {
  const AvisoError({required this.problema, this.alReintentar, super.key});

  final Problema problema;

  /// Si no es `null`, se muestra el botón *Reintentar*.
  final VoidCallback? alReintentar;

  @override
  Widget build(BuildContext context) {
    final reintentar = alReintentar;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        TarjetaError(problema: problema),
        const SizedBox(height: 16),
        if (reintentar != null)
          FilledButton(
            onPressed: reintentar,
            child: const Text('Reintentar'),
          ),
      ],
    );
  }
}
