import 'dart:async';

import 'package:app_tablero/src/application/busqueda_padron.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/ciudadano.dart';
import 'package:app_tablero/src/presentation/comunes/formato.dart';
import 'package:app_tablero/src/presentation/comunes/tarjeta_error.dart';
import 'package:material_ui/material_ui.dart';

/// Padrón: búsqueda por DNI y linaje de fuentes (CU-02, APP-08).
///
/// Muestra una vista por etapa de la búsqueda: inicial, cargando, sin
/// resultados, error y el ciudadano con las fuentes de las que vienen sus
/// datos.
class PantallaPadron extends StatefulWidget {
  const PantallaPadron({required this.repositorio, super.key});

  final RepositorioPadron repositorio;

  @override
  State<PantallaPadron> createState() => _PantallaPadronState();
}

class _PantallaPadronState extends State<PantallaPadron> {
  late final BusquedaPadron _busqueda = BusquedaPadron(widget.repositorio);
  final _formulario = GlobalKey<FormState>();
  final _dni = TextEditingController();

  @override
  void dispose() {
    _busqueda.dispose();
    _dni.dispose();
    super.dispose();
  }

  Future<void> _buscar() async {
    if (!(_formulario.currentState?.validate() ?? false)) return;
    await _busqueda.buscar(_dni.text);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Padrón')),
      body: ListenableBuilder(
        listenable: _busqueda,
        builder: (context, _) => ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Form(
              key: _formulario,
              child: TextFormField(
                controller: _dni,
                decoration: const InputDecoration(labelText: 'DNI'),
                keyboardType: TextInputType.number,
                textInputAction: TextInputAction.search,
                validator: _validarDni,
                onFieldSubmitted: (_) => unawaited(_buscar()),
              ),
            ),
            const SizedBox(height: 16),
            FilledButton(
              onPressed:
                  _busqueda.etapa == EtapaBusqueda.cargando ? null : _buscar,
              child: const Text('Buscar'),
            ),
            const SizedBox(height: 24),
            _resultado(),
          ],
        ),
      ),
    );
  }

  Widget _resultado() {
    final ciudadano = _busqueda.ciudadano;
    final error = _busqueda.error;
    if (ciudadano != null) return _FichaCiudadano(ciudadano: ciudadano);
    if (error != null) return TarjetaError(problema: error);
    if (_busqueda.etapa == EtapaBusqueda.cargando) {
      return const Center(
        child: CircularProgressIndicator(semanticsLabel: 'Buscando'),
      );
    }
    if (_busqueda.etapa == EtapaBusqueda.sinResultados) {
      return Text('No hay nadie con el DNI ${_busqueda.dni} en el padrón.');
    }
    return const Text(
      'Escribe un DNI de 8 dígitos para ver a la persona y de qué fuentes '
      'vienen sus datos.',
    );
  }
}

String? _validarDni(String? valor) {
  if (esDniValido((valor ?? '').trim())) return null;
  return 'El DNI tiene 8 dígitos.';
}

/// Datos del ciudadano y su linaje: un registro por fila de fuente.
class _FichaCiudadano extends StatelessWidget {
  const _FichaCiudadano({required this.ciudadano});

  final Ciudadano ciudadano;

  @override
  Widget build(BuildContext context) {
    final textos = Theme.of(context).textTheme;
    final nacimiento = ciudadano.fechaNacimiento;
    final ubigeo = ciudadano.ubigeo;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(ciudadano.nombreCompleto, style: textos.titleLarge),
            const SizedBox(height: 8),
            Text('DNI: ${ciudadano.dni ?? 'sin DNI'}'),
            if (nacimiento != null)
              Text('Fecha de nacimiento: ${fechaCorta(nacimiento)}'),
            if (ubigeo != null) Text('Ubigeo: $ubigeo'),
            Text('Fuentes: ${ciudadano.fuentesDistintas.join(', ')}'),
            const SizedBox(height: 16),
            Text('Linaje', style: textos.titleMedium),
            for (final registro in ciudadano.fuentes)
              ListTile(
                contentPadding: EdgeInsets.zero,
                leading: const Icon(Icons.description_outlined),
                title: Text('${registro.fuente} · ${registro.codigoOrigen}'),
                subtitle: Text(
                  'Importado el ${fechaCorta(registro.fechaImportacion)}',
                ),
              ),
          ],
        ),
      ),
    );
  }
}
