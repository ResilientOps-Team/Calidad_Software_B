import 'dart:async';

import 'package:app_tablero/src/application/carga.dart';
import 'package:app_tablero/src/application/monitor_plataforma.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/plataforma.dart';
import 'package:app_tablero/src/domain/semaforo.dart';
import 'package:app_tablero/src/presentation/comunes/formato.dart';
import 'package:app_tablero/src/presentation/comunes/tarjeta_error.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:material_ui/material_ui.dart';

/// Estado de la plataforma: servicios, nodos de la base de datos y SLOs
/// con su semáforo (CU-07, APP-09).
///
/// Se actualiza sola cada [intervalo] mientras está abierta: al apagar
/// `nodo-centro`, la base de datos pasa a ámbar y lo demás sigue en verde.
class PantallaPlataforma extends StatefulWidget {
  const PantallaPlataforma({
    required this.repositorio,
    super.key,
    this.intervalo = const Duration(seconds: 15),
  });

  final RepositorioPlataforma repositorio;

  /// Tiempo entre dos actualizaciones.
  final Duration intervalo;

  @override
  State<PantallaPlataforma> createState() => _PantallaPlataformaState();
}

class _PantallaPlataformaState extends State<PantallaPlataforma> {
  late final MonitorPlataforma _monitor = MonitorPlataforma(
    widget.repositorio,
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
          title: const Text('Estado de la plataforma'),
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
    final estado = _monitor.estado;
    final error = _monitor.error;
    if (_monitor.etapa == EtapaCarga.cargando) {
      return const Center(
        child: CircularProgressIndicator(semanticsLabel: 'Cargando'),
      );
    }
    if (estado == null) {
      return ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (error != null) TarjetaError(problema: error),
          const SizedBox(height: 16),
          FilledButton(onPressed: _actualizar, child: const Text('Reintentar')),
        ],
      );
    }
    if (estado.vacio) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Text(
            'Prometheus todavía no tiene servicios ni nodos que consultar. '
            'Aparecen cuando se levanta la plataforma con el compose.',
            textAlign: TextAlign.center,
          ),
        ),
      );
    }
    return _Estado(
      estado: estado,
      actualizadoEn: _monitor.actualizadoEn,
      intervalo: widget.intervalo,
      error: error,
    );
  }
}

/// Las tres secciones del estado y cuándo se actualizó.
class _Estado extends StatelessWidget {
  const _Estado({
    required this.estado,
    required this.intervalo,
    this.actualizadoEn,
    this.error,
  });

  final EstadoPlataforma estado;
  final Duration intervalo;
  final DateTime? actualizadoEn;

  /// Falla de la última actualización: se sigue mostrando el estado
  /// anterior.
  final Problema? error;

  @override
  Widget build(BuildContext context) {
    final hora = actualizadoEn;
    final fallo = error;
    final baseDeDatos = estado.baseDeDatos;
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        if (fallo != null) ...[
          const Text('No se pudo actualizar; se muestra el último estado.'),
          const SizedBox(height: 8),
          TarjetaError(problema: fallo),
          const SizedBox(height: 16),
        ],
        if (hora != null)
          Text(
            'Actualizado a las ${horaCorta(hora)} · se actualiza cada '
            '${intervalo.inSeconds} s',
          ),
        const _Seccion('Servicios'),
        for (final servicio in estado.servicios)
          _FilaSemaforo(
            titulo: servicio.nombre,
            detalle: servicio.enLinea ? 'En línea' : 'No responde',
            semaforo: servicio.semaforo,
          ),
        const _Seccion('Base de datos'),
        if (baseDeDatos != null)
          _FilaSemaforo(
            titulo: 'Réplicas',
            detalle: _detalleBaseDeDatos(estado, baseDeDatos),
            semaforo: baseDeDatos,
          ),
        for (final nodo in estado.nodos)
          _FilaSemaforo(
            titulo: nodo.nombre,
            detalle: nodo.enLinea ? 'En línea' : 'No responde',
            semaforo: nodo.semaforo,
          ),
        const _Seccion('SLOs'),
        for (final slo in estado.slos)
          _FilaSemaforo(
            titulo: slo.nombre,
            detalle: '${slo.objetivo} · ${_detalleSlo(slo)}',
            semaforo: slo.semaforo,
          ),
      ],
    );
  }
}

String _detalleBaseDeDatos(EstadoPlataforma estado, EstadoSemaforo color) {
  final nodos = '${estado.nodosEnLinea} de ${estado.nodos.length} nodos '
      'en línea';
  if (color == EstadoSemaforo.verde) return nodos;
  if (color == EstadoSemaforo.ambar) return '$nodos · sigue con quórum';
  return '$nodos · sin quórum';
}

String _detalleSlo(EstadoSlo slo) {
  if (!slo.conDatos) return 'Sin datos todavía';
  if (slo.alertaActiva) return 'Alerta activa';
  final burnRate = slo.burnRate;
  if (burnRate == null) return 'Cumple';
  return 'Burn rate 1 h: ${burnRate.toStringAsFixed(1)}';
}

class _Seccion extends StatelessWidget {
  const _Seccion(this.titulo);

  final String titulo;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(top: 24, bottom: 4),
      child: Text(titulo, style: Theme.of(context).textTheme.titleMedium),
    );
  }
}

/// Fila con el color del semáforo, que también se dice en palabras para no
/// depender solo del color.
class _FilaSemaforo extends StatelessWidget {
  const _FilaSemaforo({
    required this.titulo,
    required this.detalle,
    required this.semaforo,
  });

  final String titulo;
  final String detalle;

  /// `null` si no hay datos.
  final EstadoSemaforo? semaforo;

  @override
  Widget build(BuildContext context) {
    final color = semaforo;
    return ListTile(
      contentPadding: EdgeInsets.zero,
      leading: Icon(_icono(color), color: _color(color)),
      title: Text(titulo),
      subtitle: Text(detalle),
      trailing: Text(nombreSemaforo(color)),
    );
  }
}

/// Nombre del [semaforo] para mostrar en pantalla; `Sin datos` si es `null`.
String nombreSemaforo(EstadoSemaforo? semaforo) {
  if (semaforo == null) return 'Sin datos';
  return switch (semaforo) {
    EstadoSemaforo.verde => 'Verde',
    EstadoSemaforo.ambar => 'Ámbar',
    EstadoSemaforo.rojo => 'Rojo',
  };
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
