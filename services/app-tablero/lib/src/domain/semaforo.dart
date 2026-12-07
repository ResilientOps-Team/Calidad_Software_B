/// Color del semáforo de un indicador frente a su SLO.
enum EstadoSemaforo { verde, ambar, rojo }

/// Sentido en el que mejora un indicador.
enum Sentido { mayorEsMejor, menorEsMejor }

/// Objetivo de nivel de servicio (SLO) de un indicador.
class Slo {
  Slo({required this.umbral, required this.margen, required this.sentido}) {
    if (!umbral.isFinite) {
      throw ArgumentError.value(umbral, 'umbral', 'debe ser un número finito');
    }
    if (!margen.isFinite || margen < 0) {
      throw ArgumentError.value(margen, 'margen', 'debe ser finito y >= 0');
    }
  }

  final double umbral;
  final double margen;
  final Sentido sentido;

  EstadoSemaforo evaluar(double valor) {
    if (!valor.isFinite) {
      throw ArgumentError.value(valor, 'valor', 'debe ser un número finito');
    }
    if (sentido == Sentido.mayorEsMejor) {
      if (valor < umbral) return EstadoSemaforo.rojo;
      if (valor < umbral + margen) return EstadoSemaforo.ambar;
      return EstadoSemaforo.verde;
    }
    if (valor > umbral) return EstadoSemaforo.rojo;
    if (valor > umbral - margen) return EstadoSemaforo.ambar;
    return EstadoSemaforo.verde;
  }
}
