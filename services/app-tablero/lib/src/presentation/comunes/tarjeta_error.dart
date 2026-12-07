import 'package:ated_chasis/ated_chasis.dart';
import 'package:material_ui/material_ui.dart';

/// Error de la API con su título, su detalle y el `trace_id` seleccionable
/// para copiarlo en un reporte (RNF-APP-10).
class TarjetaError extends StatelessWidget {
  const TarjetaError({required this.problema, super.key});

  final Problema problema;

  @override
  Widget build(BuildContext context) {
    final colores = Theme.of(context).colorScheme;
    final textos = Theme.of(context).textTheme;
    return Semantics(
      liveRegion: true,
      child: Card(
        color: colores.errorContainer,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: DefaultTextStyle.merge(
            style: TextStyle(color: colores.onErrorContainer),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  problema.title,
                  style: textos.titleMedium?.copyWith(
                    color: colores.onErrorContainer,
                  ),
                ),
                if (problema.detail.isNotEmpty) Text(problema.detail),
                if (problema.traceId.isNotEmpty)
                  SelectableText('Traza: ${problema.traceId}'),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
