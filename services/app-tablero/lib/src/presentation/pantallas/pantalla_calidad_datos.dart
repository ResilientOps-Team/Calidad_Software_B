import 'dart:async';

import 'package:app_tablero/src/application/carga.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/calidad_datos.dart';
import 'package:app_tablero/src/presentation/comunes/formato.dart';
import 'package:app_tablero/src/presentation/comunes/tarjeta_error.dart';
import 'package:material_ui/material_ui.dart';

/// Calidad de datos del padrón: duplicados, inconsistencias y completitud
/// (CU-03, APP-08).
///
/// Carga el reporte al abrirse y muestra una vista por estado: cargando,
/// error, vacío (sin importaciones) y datos.
class PantallaCalidadDatos extends StatefulWidget {
  const PantallaCalidadDatos({required this.repositorio, super.key});

  final RepositorioPadron repositorio;

  @override
  State<PantallaCalidadDatos> createState() => _PantallaCalidadDatosState();
}

class _PantallaCalidadDatosState extends State<PantallaCalidadDatos> {
  late final Carga<ReporteCalidadDatos> _carga =
      Carga<ReporteCalidadDatos>(widget.repositorio.calidadDatos);

  @override
  void initState() {
    super.initState();
    unawaited(_carga.cargar());
  }

  @override
  void dispose() {
    _carga.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Calidad de datos'),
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
        builder: (context, _) => _contenido(),
      ),
    );
  }

  Widget _contenido() {
    final reporte = _carga.datos;
    final error = _carga.error;
    if (_carga.etapa == EtapaCarga.cargando) {
      return const Center(
        child: CircularProgressIndicator(semanticsLabel: 'Cargando'),
      );
    }
    if (error != null) {
      return ListView(
        padding: const EdgeInsets.all(16),
        children: [
          TarjetaError(problema: error),
          const SizedBox(height: 16),
          FilledButton(
            onPressed: () => unawaited(_carga.cargar()),
            child: const Text('Reintentar'),
          ),
        ],
      );
    }
    if (reporte == null || reporte.registrosImportados <= 0) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Text(
            'Todavía no hay importaciones. El reporte aparece cuando se '
            'importa la primera fuente.',
            textAlign: TextAlign.center,
          ),
        ),
      );
    }
    return _Reporte(reporte: reporte);
  }
}

/// Reporte con datos: cifras generales, inconsistencias, campos y fuentes.
class _Reporte extends StatelessWidget {
  const _Reporte({required this.reporte});

  final ReporteCalidadDatos reporte;

  @override
  Widget build(BuildContext context) {
    final textos = Theme.of(context).textTheme;
    final inconsistencias = reporte.inconsistenciasOrdenadas;
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            _Cifra(
              titulo: 'Registros importados',
              valor: '${reporte.registrosImportados}',
            ),
            _Cifra(
              titulo: 'Ciudadanos únicos',
              valor: '${reporte.ciudadanosUnicos}',
            ),
            _Cifra(
              titulo: 'Duplicados',
              valor: '${reporte.duplicados} '
                  '(${porcentaje(reporte.porcentajeDuplicados)})',
            ),
            _Cifra(
              titulo: 'Inconsistencias',
              valor: '${reporte.inconsistencias}',
            ),
            _Cifra(
              titulo: 'Completitud',
              valor: porcentaje(reporte.completitud),
            ),
            _Cifra(
              titulo: 'Importaciones pendientes',
              valor: '${reporte.importacionesPendientes}',
            ),
          ],
        ),
        const SizedBox(height: 24),
        Text('Inconsistencias por tipo', style: textos.titleMedium),
        if (inconsistencias.isEmpty) const Text('Sin inconsistencias.'),
        for (final entrada in inconsistencias)
          ListTile(
            contentPadding: EdgeInsets.zero,
            title: Text(entrada.key.replaceAll('_', ' ')),
            trailing: Text('${entrada.value}'),
          ),
        const SizedBox(height: 16),
        Text('Campos menos completos', style: textos.titleMedium),
        for (final entrada in reporte.camposMenosCompletos)
          ListTile(
            contentPadding: EdgeInsets.zero,
            title: Text(entrada.key.replaceAll('_', ' ')),
            subtitle: LinearProgressIndicator(
              value: (entrada.value / 100).clamp(0, 1).toDouble(),
              semanticsLabel: entrada.key.replaceAll('_', ' '),
              semanticsValue: porcentaje(entrada.value),
            ),
            trailing: Text(porcentaje(entrada.value)),
          ),
        const SizedBox(height: 16),
        Text('Por fuente', style: textos.titleMedium),
        for (final fuente in reporte.porFuente)
          ListTile(
            contentPadding: EdgeInsets.zero,
            title: Text(fuente.fuente),
            subtitle: Text('${fuente.registros} registros'),
            trailing: Text(porcentaje(fuente.completitud)),
          ),
        const SizedBox(height: 16),
        Text('Generado el ${fechaCorta(reporte.generadoEn)}'),
      ],
    );
  }
}

/// Una cifra general del reporte con su título.
class _Cifra extends StatelessWidget {
  const _Cifra({required this.titulo, required this.valor});

  final String titulo;
  final String valor;

  @override
  Widget build(BuildContext context) {
    final textos = Theme.of(context).textTheme;
    return SizedBox(
      width: 200,
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(titulo, style: textos.labelLarge),
              const SizedBox(height: 4),
              Text(valor, style: textos.titleLarge),
            ],
          ),
        ),
      ),
    );
  }
}
