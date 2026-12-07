import 'dart:async';

import 'package:app_tablero/src/application/carga.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/calidad_datos.dart';
import 'package:app_tablero/src/presentation/comunes/aviso_error.dart';
import 'package:app_tablero/src/presentation/comunes/formato.dart';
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

  void _recargar() => unawaited(_carga.cargar());

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Calidad de datos'),
        actions: [
          IconButton(
            onPressed: _recargar,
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
        children: [AvisoError(problema: error, alReintentar: _recargar)],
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
///
/// Cada parte es su propio widget, para que ningún `build` crezca (APP-15).
class _Reporte extends StatelessWidget {
  const _Reporte({required this.reporte});

  final ReporteCalidadDatos reporte;

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        _CifrasGenerales(reporte: reporte),
        _Seccion(
          titulo: 'Inconsistencias por tipo',
          siEstaVacia: 'Sin inconsistencias.',
          filas: [
            for (final entrada in reporte.inconsistenciasOrdenadas)
              ListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(legible(entrada.key)),
                trailing: Text('${entrada.value}'),
              ),
          ],
        ),
        _Seccion(
          titulo: 'Campos menos completos',
          filas: [
            for (final entrada in reporte.camposMenosCompletos)
              _FilaCampo(campo: entrada.key, completitud: entrada.value),
          ],
        ),
        _Seccion(
          titulo: 'Por fuente',
          filas: [
            for (final fuente in reporte.porFuente)
              ListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(fuente.fuente),
                subtitle: Text('${fuente.registros} registros'),
                trailing: Text(porcentaje(fuente.completitud)),
              ),
          ],
        ),
        const SizedBox(height: 16),
        Text('Generado el ${fechaCorta(reporte.generadoEn)}'),
      ],
    );
  }
}

/// Las seis cifras generales del reporte.
class _CifrasGenerales extends StatelessWidget {
  const _CifrasGenerales({required this.reporte});

  final ReporteCalidadDatos reporte;

  @override
  Widget build(BuildContext context) {
    final duplicados = '${reporte.duplicados} '
        '(${porcentaje(reporte.porcentajeDuplicados)})';
    return Wrap(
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
        _Cifra(titulo: 'Duplicados', valor: duplicados),
        _Cifra(titulo: 'Inconsistencias', valor: '${reporte.inconsistencias}'),
        _Cifra(titulo: 'Completitud', valor: porcentaje(reporte.completitud)),
        _Cifra(
          titulo: 'Importaciones pendientes',
          valor: '${reporte.importacionesPendientes}',
        ),
      ],
    );
  }
}

/// Una sección del reporte: título y sus filas, o un aviso si no hay.
class _Seccion extends StatelessWidget {
  const _Seccion({required this.titulo, required this.filas, this.siEstaVacia});

  final String titulo;
  final List<Widget> filas;

  /// Texto que se muestra cuando la sección no tiene filas.
  final String? siEstaVacia;

  @override
  Widget build(BuildContext context) {
    final vacia = siEstaVacia;
    return Padding(
      padding: const EdgeInsets.only(top: 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(titulo, style: Theme.of(context).textTheme.titleMedium),
          if (filas.isEmpty && vacia != null) Text(vacia),
          ...filas,
        ],
      ),
    );
  }
}

/// Un campo del padrón con su completitud en barra y en porcentaje.
class _FilaCampo extends StatelessWidget {
  const _FilaCampo({required this.campo, required this.completitud});

  final String campo;

  /// Porcentaje del campo con datos, de 0 a 100.
  final double completitud;

  @override
  Widget build(BuildContext context) {
    return ListTile(
      contentPadding: EdgeInsets.zero,
      title: Text(legible(campo)),
      subtitle: LinearProgressIndicator(
        value: (completitud / 100).clamp(0, 1).toDouble(),
        semanticsLabel: legible(campo),
        semanticsValue: porcentaje(completitud),
      ),
      trailing: Text(porcentaje(completitud)),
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
