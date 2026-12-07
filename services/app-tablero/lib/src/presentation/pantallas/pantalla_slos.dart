import 'dart:async';

import 'package:app_tablero/src/application/carga.dart';
import 'package:app_tablero/src/application/monitor_en_vivo.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/slos.dart';
import 'package:app_tablero/src/presentation/comunes/formato.dart';
import 'package:app_tablero/src/presentation/comunes/semaforo.dart';
import 'package:app_tablero/src/presentation/comunes/tarjeta_error.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:material_ui/material_ui.dart';

/// Panel de los 4 SLOs del módulo 7 (APP-19): cuánto cumple cada uno en la
/// última hora, sus burn rates por ventana y las alertas de la plataforma,
/// según Prometheus.
///
/// Se abre desde el estado de la plataforma y se actualiza solo cada
/// [intervalo].
class PantallaSlos extends StatefulWidget {
  const PantallaSlos({
    required this.repositorio,
    super.key,
    this.intervalo = const Duration(seconds: 15),
  });

  final RepositorioPlataforma repositorio;

  /// Tiempo entre dos actualizaciones.
  final Duration intervalo;

  @override
  State<PantallaSlos> createState() => _PantallaSlosState();
}

class _PantallaSlosState extends State<PantallaSlos> {
  late final MonitorEnVivo<PanelSlos> _monitor = MonitorEnVivo<PanelSlos>(
    widget.repositorio.panelSlos,
    intervalo: widget.intervalo,
  );

  @override
  void initState() {
    super.initState();
    unawaited(_monitor.iniciar());
  }

  @override
  void dispose() {
    _monitor.dispose();
    super.dispose();
  }

  void _actualizar() => unawaited(_monitor.actualizar());

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: _monitor,
      builder: (context, _) => Scaffold(
        appBar: AppBar(
          title: const Text('SLOs del módulo 7'),
          actions: [
            IconButton(
              onPressed: _monitor.actualizando ? null : _actualizar,
              tooltip: 'Actualizar',
              icon: const Icon(Icons.refresh),
            ),
          ],
        ),
        body: _contenido(),
      ),
    );
  }

  Widget _contenido() {
    final panel = _monitor.datos;
    final error = _monitor.error;
    if (_monitor.etapa == EtapaCarga.cargando) {
      return const Center(
        child: CircularProgressIndicator(semanticsLabel: 'Cargando'),
      );
    }
    if (panel == null) {
      return ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (error != null) TarjetaError(problema: error),
          const SizedBox(height: 16),
          FilledButton(onPressed: _actualizar, child: const Text('Reintentar')),
        ],
      );
    }
    if (panel.vacio) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Text(
            'Prometheus todavía no mide los SLOs. Aparecen cuando el gateway '
            'empieza a recibir tráfico.',
            textAlign: TextAlign.center,
          ),
        ),
      );
    }
    return _Panel(
      panel: panel,
      actualizadoEn: _monitor.actualizadoEn,
      intervalo: widget.intervalo,
      error: error,
    );
  }
}

/// Una tarjeta por SLO y la lista de alertas.
class _Panel extends StatelessWidget {
  const _Panel({
    required this.panel,
    required this.intervalo,
    this.actualizadoEn,
    this.error,
  });

  final PanelSlos panel;
  final Duration intervalo;
  final DateTime? actualizadoEn;

  /// Falla de la última actualización: se sigue mostrando el panel
  /// anterior.
  final Problema? error;

  @override
  Widget build(BuildContext context) {
    final hora = actualizadoEn;
    final fallo = error;
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        if (fallo != null) ...[
          const Text('No se pudo actualizar; se muestra el último panel.'),
          const SizedBox(height: 8),
          TarjetaError(problema: fallo),
          const SizedBox(height: 16),
        ],
        if (hora != null)
          Text(
            'Actualizado a las ${horaCorta(hora)} · se actualiza cada '
            '${intervalo.inSeconds} s',
          ),
        const SizedBox(height: 8),
        for (final slo in panel.slos) _TarjetaSlo(slo: slo, panel: panel),
        const SizedBox(height: 16),
        Text('Alertas', style: Theme.of(context).textTheme.titleMedium),
        if (panel.alertas.isEmpty)
          const Padding(
            padding: EdgeInsets.symmetric(vertical: 8),
            child: Text('No hay alertas disparadas ni pendientes.'),
          ),
        for (final alerta in panel.alertas)
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: Icon(
              alerta.disparada
                  ? Icons.notifications_active
                  : Icons.notifications_none,
            ),
            title: Text(alerta.nombre),
            subtitle: Text(detalleAlerta(alerta)),
            trailing: Text(alerta.disparada ? 'Disparada' : 'Pendiente'),
          ),
      ],
    );
  }
}

/// Un SLO: semáforo, objetivo, medición, burn rates y sus alertas.
class _TarjetaSlo extends StatelessWidget {
  const _TarjetaSlo({required this.slo, required this.panel});

  final DetalleSlo slo;
  final PanelSlos panel;

  @override
  Widget build(BuildContext context) {
    final textos = Theme.of(context).textTheme;
    final resumen = slo.resumen;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                IconoSemaforo(slo.semaforo),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(resumen.nombre, style: textos.titleMedium),
                ),
                Text(nombreSemaforo(slo.semaforo)),
              ],
            ),
            const SizedBox(height: 8),
            Text('Objetivo: ${resumen.objetivo}'),
            Text(medicionSlo(slo, panel)),
            if (slo.burnRates.isNotEmpty) Text(burnRatesSlo(slo)),
            for (final alerta in slo.alertas) Text(alertaDelSlo(alerta)),
          ],
        ),
      ),
    );
  }
}

/// Lo que mide Prometheus del [slo], en palabras.
String medicionSlo(DetalleSlo slo, PanelSlos panel) {
  final cumplimiento = slo.cumplimiento;
  final meta = slo.meta;
  switch (slo.id) {
    case IdSlo.disponibilidad:
    case IdSlo.latencia:
      if (cumplimiento == null || meta == null) {
        return 'Sin tráfico en la última hora.';
      }
      final que = slo.id == IdSlo.disponibilidad
          ? 'Respuestas sin error 5xx'
          : 'Peticiones en ≤ 300 ms';
      return '$que en la última hora: ${porcentaje(cumplimiento * 100)} '
          '(meta ${porcentaje(meta * 100)})';
    case IdSlo.ceroErroresConNodoCaido:
      if (panel.nodos == 0) return 'Sin nodos de la base de datos que medir.';
      return 'Nodos caídos: ${panel.nodosCaidos} de ${panel.nodos}';
    case IdSlo.mensajesDeCampana:
      return 'Sin métricas todavía: el worker de notificaciones (G4) aún no '
          'publica cuánto tarda cada mensaje.';
  }
}

/// Burn rate de cada ventana, de la más corta a la más larga; `—` sin
/// tráfico.
String burnRatesSlo(DetalleSlo slo) {
  final partes = [
    for (final ventana in ventanasBurnRate)
      '${_nombreVentana(ventana)}: ${_numero(slo.burnRates[ventana])}',
  ];
  return 'Burn rate · ${partes.join(' · ')}';
}

/// La [alerta] de un SLO en una línea.
String alertaDelSlo(AlertaPrometheus alerta) {
  final estado = alerta.disparada ? 'disparada' : 'pendiente';
  return 'Alerta $estado: ${alerta.nombre}';
}

/// Severidad y componente de la [alerta], si los tiene.
String detalleAlerta(AlertaPrometheus alerta) {
  final partes = [
    if (alerta.severidad != null) 'Severidad: ${alerta.severidad}',
    if (alerta.sobre != null) 'En: ${alerta.sobre}',
    if (alerta.slo != null) 'SLO: ${alerta.slo}',
  ];
  return partes.isEmpty ? 'Sin detalle' : partes.join(' · ');
}

String _nombreVentana(String ventana) =>
    ventana.replaceFirst('m', ' min').replaceFirst('h', ' h');

String _numero(double? valor) => valor == null ? '—' : valor.toStringAsFixed(1);
