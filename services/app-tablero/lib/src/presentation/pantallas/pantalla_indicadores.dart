import 'dart:async';

import 'package:app_tablero/src/application/carga.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/indicadores.dart';
import 'package:app_tablero/src/presentation/comunes/tarjeta_error.dart';
import 'package:material_ui/material_ui.dart';

/// Indicadores de eventos por región, provincia o distrito (CU-05, APP-08).
///
/// Cambiar el nivel vuelve a pedir los indicadores. La API todavía no filtra
/// por un ubigeo superior, así que el filtro por prefijo se hace en la app
/// (observación C-05 de `api/revision-contratos.md`).
class PantallaIndicadores extends StatefulWidget {
  const PantallaIndicadores({required this.repositorio, super.key});

  final RepositorioIndicadores repositorio;

  @override
  State<PantallaIndicadores> createState() => _PantallaIndicadoresState();
}

class _PantallaIndicadoresState extends State<PantallaIndicadores> {
  late final Carga<Indicadores> _carga = Carga<Indicadores>(_obtener);
  final _filtro = TextEditingController();
  NivelGeografico _nivel = NivelGeografico.region;

  @override
  void initState() {
    super.initState();
    unawaited(_carga.cargar());
  }

  @override
  void dispose() {
    _carga.dispose();
    _filtro.dispose();
    super.dispose();
  }

  Future<Indicadores> _obtener() => widget.repositorio.obtener(nivel: _nivel);

  void _cambiarNivel(NivelGeografico nivel) {
    setState(() => _nivel = nivel);
    unawaited(_carga.cargar());
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Indicadores'),
        actions: [
          IconButton(
            onPressed: () => unawaited(_carga.cargar()),
            tooltip: 'Actualizar',
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: ListenableBuilder(
        listenable: _carga,
        builder: (context, _) => ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Wrap(
              spacing: 8,
              children: [
                for (final nivel in NivelGeografico.values)
                  ChoiceChip(
                    label: Text(_nombreNivel(nivel)),
                    selected: nivel == _nivel,
                    onSelected: (_) => _cambiarNivel(nivel),
                  ),
              ],
            ),
            const SizedBox(height: 16),
            TextField(
              controller: _filtro,
              decoration: const InputDecoration(
                labelText: 'Dentro del ubigeo',
                helperText: 'Por ejemplo, 13 para La Libertad',
              ),
              keyboardType: TextInputType.number,
              onChanged: (_) => setState(() {}),
            ),
            const SizedBox(height: 24),
            ..._resultado(context),
          ],
        ),
      ),
    );
  }

  List<Widget> _resultado(BuildContext context) {
    final error = _carga.error;
    final datos = _carga.datos;
    if (_carga.etapa == EtapaCarga.cargando) {
      return const [
        Center(child: CircularProgressIndicator(semanticsLabel: 'Cargando')),
      ];
    }
    if (error != null) {
      return [
        TarjetaError(problema: error),
        const SizedBox(height: 16),
        FilledButton(
          onPressed: () => unawaited(_carga.cargar()),
          child: const Text('Reintentar'),
        ),
      ];
    }
    final padre = _filtro.text.trim();
    final filtrados = padre.isEmpty ? datos : datos?.dentroDe(padre);
    if (filtrados == null || filtrados.indicadores.isEmpty) {
      return [
        Text(
          padre.isEmpty
              ? 'Todavía no hay eventos registrados en este nivel.'
              : 'Ningún ubigeo de este nivel empieza con $padre.',
        ),
      ];
    }
    final ordenados = filtrados.ordenadosPorTotal;
    final maximo = ordenados.first.totalEventos;
    return [
      Text(
        '${filtrados.totalEventos} eventos en ${ordenados.length} ubigeos',
        style: Theme.of(context).textTheme.titleMedium,
      ),
      for (final indicador in ordenados)
        _FilaIndicador(
          indicador: indicador,
          proporcion: maximo <= 0 ? 0 : indicador.totalEventos / maximo,
        ),
    ];
  }
}

/// Un ubigeo con su total de eventos y una barra relativa al mayor.
class _FilaIndicador extends StatelessWidget {
  const _FilaIndicador({required this.indicador, required this.proporcion});

  final Indicador indicador;

  /// Total del ubigeo dividido entre el mayor total de la lista, de 0 a 1.
  final double proporcion;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Expanded(child: Text(indicador.nombre)),
              Text('${indicador.totalEventos}'),
            ],
          ),
          Text('Ubigeo ${indicador.codigo}'),
          const SizedBox(height: 4),
          // La barra solo acepta un valor numérico en su semántica: el total va
          // en la etiqueta y Flutter calcula el porcentaje desde `value`.
          LinearProgressIndicator(
            value: proporcion,
            semanticsLabel:
                '${indicador.nombre}: ${indicador.totalEventos} eventos',
          ),
        ],
      ),
    );
  }
}

String _nombreNivel(NivelGeografico nivel) {
  return switch (nivel) {
    NivelGeografico.region => 'Región',
    NivelGeografico.provincia => 'Provincia',
    NivelGeografico.distrito => 'Distrito',
  };
}
