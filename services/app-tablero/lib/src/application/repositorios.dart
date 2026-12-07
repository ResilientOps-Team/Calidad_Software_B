/// Repositorios que usa el tablero, sin detalles de HTTP.
///
/// La capa `api` los implementa contra el gateway; las pruebas de la capa
/// `application` y de las pantallas los reemplazan con mocks (`mocktail`).
///
/// Si una llamada falla, las implementaciones lanzan `ErrorApi` de
/// `ated_chasis`, que siempre trae un `Problema` (RFC 9457) para mostrar.
library;

import 'package:app_tablero/src/domain/calidad_datos.dart';
import 'package:app_tablero/src/domain/campana.dart';
import 'package:app_tablero/src/domain/ciudadano.dart';
import 'package:app_tablero/src/domain/indicadores.dart';
import 'package:app_tablero/src/domain/plataforma.dart';
import 'package:app_tablero/src/domain/sesion.dart';
import 'package:app_tablero/src/domain/slos.dart';

/// Inicio de sesión con el emisor de tokens del gateway.
abstract class RepositorioSesion {
  Future<Sesion> iniciar({required String usuario, required Rol rol});
}

/// Padrón ciudadano (G2): búsqueda por DNI y calidad de datos.
abstract class RepositorioPadron {
  /// El ciudadano con ese [dni], o `null` si no está en el padrón
  /// (observación C-03 de `api/revision-contratos.md`).
  Future<Ciudadano?> buscarPorDni(String dni);

  Future<ReporteCalidadDatos> calidadDatos();
}

/// Indicadores de eventos (G4).
abstract class RepositorioIndicadores {
  /// Indicadores del [nivel] con los eventos desde la fecha [desde].
  Future<Indicadores> obtener({
    NivelGeografico nivel = NivelGeografico.region,
    DateTime? desde,
  });
}

/// Campañas de notificación (G4).
abstract class RepositorioCampanas {
  Future<Campana> crear(NuevaCampana campana);

  /// La campaña con ese [id], con su avance actual.
  Future<Campana> obtener(String id);
}

/// Estado de la plataforma (CU-07) según Prometheus.
abstract class RepositorioPlataforma {
  /// Servicios, nodos de la base de datos y SLOs en este momento.
  Future<EstadoPlataforma> obtener();

  /// Detalle de los 4 SLOs del módulo 7 y las alertas (APP-19).
  Future<PanelSlos> panelSlos();
}
