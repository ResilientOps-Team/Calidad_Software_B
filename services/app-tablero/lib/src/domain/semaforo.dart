/// Color del semáforo de un indicador frente a su SLO.
enum EstadoSemaforo { verde, ambar, rojo }

/// Sentido en el que mejora un indicador.
enum Sentido { mayorEsMejor, menorEsMejor }

/// Objetivo de nivel de servicio (SLO) de un indicador.
class Slo {
  Slo({required this.umbral, required this.margen, required this.sentido});

  final double umbral;
  final double margen;
  final Sentido sentido;

  EstadoSemaforo evaluar(double valor) {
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
