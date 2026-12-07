import 'package:app_tablero/src/application/formulario_campana.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/application/seguimiento_campana.dart';
import 'package:app_tablero/src/domain/campana.dart';
import 'package:app_tablero/src/presentation/comunes/aviso_error.dart';
import 'package:app_tablero/src/presentation/comunes/formato.dart';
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
      armarCampana(
        nombre: _nombre.text,
        plantilla: _plantilla.text,
        cultivo: _cultivo.text,
        regiones: _regiones.text,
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
          _Campo(
            controlador: _nombre,
            etiqueta: 'Nombre',
            habilitado: !creando,
            validador: _exigir('Escribe el nombre de la campaña.'),
          ),
          _Campo(
            controlador: _plantilla,
            etiqueta: 'Mensaje',
            habilitado: !creando,
            lineas: 3,
            validador: _exigir('Escribe el mensaje que recibirá cada uno.'),
          ),
          _Campo(
            controlador: _cultivo,
            etiqueta: 'Cultivo',
            ayuda: 'Por ejemplo, fresa',
            habilitado: !creando,
            validador: _exigir('Escribe el cultivo de los productores.'),
          ),
          _Campo(
            controlador: _regiones,
            etiqueta: 'Regiones',
            ayuda: 'Separadas por comas: LA LIBERTAD, AREQUIPA',
            habilitado: !creando,
            validador: _validarRegiones,
          ),
          const SizedBox(height: 8),
          if (error != null) AvisoError(problema: error),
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

/// Un campo obligatorio del formulario, con su separación inferior.
class _Campo extends StatelessWidget {
  const _Campo({
    required this.controlador,
    required this.etiqueta,
    required this.habilitado,
    required this.validador,
    this.ayuda,
    this.lineas = 1,
  });

  final TextEditingController controlador;
  final String etiqueta;
  final bool habilitado;
  final FormFieldValidator<String> validador;

  /// Texto de ayuda bajo el campo.
  final String? ayuda;

  /// Líneas visibles del campo.
  final int lineas;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: TextFormField(
        controller: controlador,
        enabled: habilitado,
        decoration: InputDecoration(labelText: etiqueta, helperText: ayuda),
        maxLines: lineas,
        validator: validador,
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
        if (fallo != null) AvisoError(problema: fallo),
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

String? _validarRegiones(String? valor) {
  if (separarRegiones(valor ?? '').isNotEmpty) return null;
  return 'Escribe al menos una región.';
}

/// Validador que exige un texto con [mensaje] si el campo está vacío.
FormFieldValidator<String> _exigir(String mensaje) {
  return (valor) => (valor ?? '').trim().isEmpty ? mensaje : null;
}
