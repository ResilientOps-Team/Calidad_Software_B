/// Estado de la plataforma (CU-07) desde Prometheus.
///
/// La app no consulta Prometheus con PromQL libre: su nginx expone dos
/// rutas de solo lectura con una consulta fija cada una
/// (`nginx/default.conf`), a las que llega por el gateway como al resto de
/// la app.
library;

import 'package:app_tablero/src/api/lector_json.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/plataforma.dart';
import 'package:app_tablero/src/domain/slos.dart';
import 'package:ated_chasis/ated_chasis.dart';

/// Ruta con `up` de todos los objetivos de Prometheus.
const rutaObjetivos = '/plataforma/objetivos';

/// Ruta con los burn rates de 1 h y las alertas (`ALERTS`).
const rutaSlos = '/plataforma/slos';

/// Ruta con las series de los SLOs para el panel (APP-19): cumplimiento de
/// la última hora, burn rates de las 4 ventanas y las alertas.
const rutaDetalleSlos = '/plataforma/slos/detalle';

class RepositorioPlataformaHttp implements RepositorioPlataforma {
  RepositorioPlataformaHttp(this._cliente);

  final ClienteAted _cliente;

  /// `GET` de [rutaObjetivos] y de [rutaSlos].
  @override
  Future<EstadoPlataforma> obtener() async {
    final objetivos = leerRespuesta<List<Muestra>>(
      await _cliente.get(rutaObjetivos),
      muestrasDesdeJson,
    );
    final slos = leerRespuesta<List<Muestra>>(
      await _cliente.get(rutaSlos),
      muestrasDesdeJson,
    );
    return estadoDesdeMuestras(objetivos, slos);
  }

  /// `GET` de [rutaObjetivos] (para los nodos) y de [rutaDetalleSlos].
  @override
  Future<PanelSlos> panelSlos() async {
    final objetivos = leerRespuesta<List<Muestra>>(
      await _cliente.get(rutaObjetivos),
      muestrasDesdeJson,
    );
    final series = leerRespuesta<List<Muestra>>(
      await _cliente.get(rutaDetalleSlos),
      muestrasDesdeJson,
    );
    return panelDesdeMuestras(objetivos, series);
  }
}

/// Una serie de un vector instantáneo de Prometheus: sus etiquetas y su
/// valor, `null` si no es un número finito (por ejemplo `NaN` sin tráfico).
class Muestra {
  const Muestra({required this.etiquetas, required this.valor});

  final Map<String, String> etiquetas;
  final double? valor;

  String? operator [](String etiqueta) => etiquetas[etiqueta];
}

/// Respuesta de `/api/v1/query` de Prometheus con un resultado `vector`.
List<Muestra> muestrasDesdeJson(LectorJson json) {
  final estado = json.texto('status');
  if (estado != 'success') {
    throw FormatException('Prometheus respondió con estado $estado.');
  }
  final datos = json.objeto('data');
  final tipo = datos.texto('resultType');
  if (tipo != 'vector') {
    throw FormatException('Se esperaba un vector y llegó $tipo.');
  }
  return [
    for (final serie in datos.objetos('result'))
      Muestra(
        etiquetas: serie.textosPorClave('metric'),
        valor: _valor(serie),
      ),
  ];
}

/// El valor de una muestra viene como `[marca de tiempo, "texto"]`.
double? _valor(LectorJson serie) {
  final par = serie.lista('value');
  final texto = par.length == 2 ? par[1] : null;
  if (texto is! String) {
    throw FormatException('${serie.ruta}.value no es [tiempo, "valor"].');
  }
  final valor = double.tryParse(texto);
  if (valor == null || !valor.isFinite) return null;
  return valor;
}

/// Arma el estado con `up` de cada objetivo y las series de los SLOs.
///
/// Los nodos son los objetivos del job `cockroachdb` (etiqueta `nodo`); los
/// servicios, los demás salvo el propio Prometheus, con el nombre de su
/// etiqueta `componente` o, si no la tienen, el de su job.
EstadoPlataforma estadoDesdeMuestras(
  List<Muestra> objetivos,
  List<Muestra> slos,
) {
  final servicios = <Componente>[];
  final nodos = <Componente>[];
  for (final objetivo in objetivos) {
    final job = objetivo['job'] ?? '';
    if (job == 'prometheus') continue;
    final enLinea = objetivo.valor == 1;
    if (job == 'cockroachdb') {
      final nombre = objetivo['nodo'] ?? objetivo['instance'] ?? job;
      nodos.add(Componente(nombre: nombre, enLinea: enLinea));
    } else {
      final nombre = objetivo['componente'] ?? job;
      servicios.add(Componente(nombre: nombre, enLinea: enLinea));
    }
  }
  int porNombre(Componente a, Componente b) => a.nombre.compareTo(b.nombre);
  servicios.sort(porNombre);
  nodos.sort(porNombre);

  double? medida(String nombre) {
    for (final serie in slos) {
      if (serie['__name__'] == nombre) return serie.valor;
    }
    return null;
  }

  final alertas = <String>{};
  for (final serie in slos) {
    final slo = serie['slo'];
    final disparada =
        serie['__name__'] == 'ALERTS' && serie['alertstate'] == 'firing';
    if (disparada && slo != null) alertas.add(slo);
  }

  return EstadoPlataforma(
    servicios: servicios,
    nodos: nodos,
    slos: slosDelModulo7(
      alertasActivas: alertas,
      burnDisponibilidad: medida('ated:gateway_burn_rate:1h'),
      burnLatencia: medida('ated:api_burn_rate:1h'),
    ),
  );
}

/// Arma el panel de SLOs con `up` de cada objetivo y las series de las
/// reglas de los SLOs y de `ALERTS`.
PanelSlos panelDesdeMuestras(List<Muestra> objetivos, List<Muestra> series) {
  final nodos = estadoDesdeMuestras(objetivos, const []).nodos;
  final medidas = <String, double?>{};
  final alertas = <AlertaPrometheus>[];
  for (final serie in series) {
    final nombre = serie['__name__'];
    if (nombre == null) continue;
    if (nombre != 'ALERTS') {
      medidas[nombre] = serie.valor;
      continue;
    }
    alertas.add(
      AlertaPrometheus(
        nombre: serie['alertname'] ?? 'Alerta sin nombre',
        disparada: serie['alertstate'] == 'firing',
        slo: serie['slo'],
        severidad: serie['severity'],
        sobre: serie['nodo'] ?? serie['componente'],
      ),
    );
  }
  return panelDelModulo7(
    medidas: medidas,
    alertas: alertas,
    nodos: nodos.length,
    nodosCaidos: nodos.where((nodo) => !nodo.enLinea).length,
  );
}
