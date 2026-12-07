import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/application/seguimiento_campana.dart';
import 'package:app_tablero/src/domain/campana.dart';
import 'package:app_tablero/src/presentation/comunes/formato.dart';
import 'package:app_tablero/src/presentation/comunes/tarjeta_error.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:material_ui/material_ui.dart';

/// Campañas: crear una campaña segmentada y ver su avance en vivo (CU-06,
/// APP-08).
///
/// Antes de crearla muestra el formulario; después, el avance, que se
/// actualiza cada 2 segundos hasta que la campaña termina.
class PantallaCampanas extends StatefulWidget {
  const PantallaCampanas({required this.repositorio, super.key});

  final RepositorioCampanas repositorio;

  @override
  State<PantallaCampanas> createState() => _PantallaCampanasState();
}

class _PantallaCampanasState extends State<PantallaCampanas> {
  late final SeguimientoCampana _seguimiento =
      SeguimientoCampana(widget.repositorio);
  final _formulario = GlobalKey<FormState>();
  final _nombre = TextEditingController();
  final _plantilla = TextEditingController();
  final _cultivo = TextEditingController();
  final _regiones = TextEditingController();

  @override
  void dispose() {
    _seguimiento.dispose();
    _nombre.dispose();
    _plantilla.dispose();
    _cultivo.dispose();
    _regiones.dispose();
    super.dispose();
  }

  Future<void> _crear() async {
    if (!(_formulario.currentState?.validate() ?? false)) return;
    await _seguimiento.crear(
      NuevaCampana(
        nombre: _nombre.text.trim(),
        plantilla: _plantilla.text.trim(),
        criterios: CriteriosSegmentacion(
          cultivo: _cultivo.text.trim(),
          regiones: _separarRegiones(_regiones.text),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Campañas')),
      body: ListenableBuilder(
        listenable: _seguimiento,
        builder: (context, _) {
          final campana = _seguimiento.campana;
          if (campana == null) return _formularioDeCampana();
          return _AvanceCampana(
            campana: campana,
            error: _seguimiento.error,
            alCrearOtra: _seguimiento.reiniciar,
          );
        },
      ),
    );
  }

  Widget _formularioDeCampana() {
    final creando = _seguimiento.creando;
    final error = _seguimiento.error;
    return Form(
      key: _formulario,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          TextFormField(
            controller: _nombre,
            enabled: !creando,
            decoration: const InputDecoration(labelText: 'Nombre'),
            validator: _exigir('Escribe el nombre de la campaña.'),
          ),
          const SizedBox(height: 16),
          TextFormField(
            controller: _plantilla,
            enabled: !creando,
            decoration: const InputDecoration(labelText: 'Mensaje'),
            maxLines: 3,
            validator: _exigir('Escribe el mensaje que recibirá cada uno.'),
          ),
          const SizedBox(height: 16),
          TextFormField(
            controller: _cultivo,
            enabled: !creando,
            decoration: const InputDecoration(
              labelText: 'Cultivo',
              helperText: 'Por ejemplo, fresa',
            ),
            validator: _exigir('Escribe el cultivo de los productores.'),
          ),
          const SizedBox(height: 16),
          TextFormField(
            controller: _regiones,
            enabled: !creando,
            decoration: const InputDecoration(
              labelText: 'Regiones',
              helperText: 'Separadas por comas: LA LIBERTAD, AREQUIPA',
            ),
            validator: _validarRegiones,
          ),
          const SizedBox(height: 24),
          if (error != null)
            Padding(
              padding: const EdgeInsets.only(bottom: 16),
              child: TarjetaError(problema: error),
            ),
          FilledButton(
            onPressed: creando ? null : _crear,
            child: creando
                ? const SizedBox.square(
                    dimension: 20,
                    child: CircularProgressIndicator(
                      strokeWidth: 2,
                      semanticsLabel: 'Creando',
                    ),
                  )
                : const Text('Crear campaña'),
          ),
        ],
      ),
    );
  }
}

/// Avance de la campaña creada, con los mensajes procesados y su estado.
class _AvanceCampana extends StatelessWidget {
  const _AvanceCampana({
    required this.campana,
    required this.alCrearOtra,
    this.error,
  });

  final Campana campana;
  final VoidCallback alCrearOtra;

  /// Falla de la última consulta del avance; se sigue consultando.
  final Problema? error;

  @override
  Widget build(BuildContext context) {
    final textos = Theme.of(context).textTheme;
    final avance = porcentaje(campana.avance * 100);
    final traza = campana.traceId;
    final fallo = error;
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text(campana.nombre, style: textos.titleLarge),
        const SizedBox(height: 8),
        Text('Estado: ${nombreEstado(campana.estado)}'),
        const SizedBox(height: 16),
        LinearProgressIndicator(
          value: campana.avance,
          semanticsLabel: 'Avance de la campaña',
          semanticsValue: avance,
        ),
        const SizedBox(height: 8),
        Text(
          '${campana.procesados} de ${campana.total} mensajes procesados '
          '($avance)',
        ),
        Text(
          'Enviados: ${campana.enviados} · Fallidos: ${campana.fallidos} · '
          'Pendientes: ${campana.pendientes}',
        ),
        Text(
          '${campana.mensajesPorSegundo.toStringAsFixed(0)} '
          'mensajes por segundo',
        ),
        if (traza != null) SelectableText('Traza: $traza'),
        const SizedBox(height: 16),
        if (fallo != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 16),
            child: TarjetaError(problema: fallo),
          ),
        if (campana.terminada) ...[
          const Text('La campaña terminó.'),
          const SizedBox(height: 16),
          FilledButton(
            onPressed: alCrearOtra,
            child: const Text('Crear otra campaña'),
          ),
        ] else
          const Text('El avance se actualiza cada 2 segundos.'),
      ],
    );
  }
}

/// Nombre del [estado] para mostrar en pantalla.
String nombreEstado(EstadoCampana estado) {
  return switch (estado) {
    EstadoCampana.borrador => 'Borrador',
    EstadoCampana.enCola => 'En cola',
    EstadoCampana.enviando => 'Enviando',
    EstadoCampana.enEspera => 'En espera',
    EstadoCampana.completada => 'Completada',
    EstadoCampana.fallida => 'Fallida',
  };
}

/// Regiones de [texto] separadas por comas, sin espacios y en mayúsculas.
List<String> _separarRegiones(String texto) {
  return [
    for (final region in texto.split(','))
      if (region.trim().isNotEmpty) region.trim().toUpperCase(),
  ];
}

String? _validarRegiones(String? valor) {
  if (_separarRegiones(valor ?? '').isNotEmpty) return null;
  return 'Escribe al menos una región.';
}

/// Validador que exige un texto con [mensaje] si el campo está vacío.
FormFieldValidator<String> _exigir(String mensaje) {
  return (valor) => (valor ?? '').trim().isEmpty ? mensaje : null;
}
