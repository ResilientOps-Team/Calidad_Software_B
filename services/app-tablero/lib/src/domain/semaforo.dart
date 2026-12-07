/// Semáforo de un indicador frente a su SLO (kata APP-04).
///
/// - Rojo: el valor medido no cumple el umbral.
/// - Ámbar: cumple, pero su holgura frente al umbral es menor que el margen.
/// - Verde: cumple con una holgura igual o mayor que el margen.
///
/// El margen va en las mismas unidades que el umbral. Con `margen: 0` no
/// hay zona ámbar.
library;

/// Color del semáforo de un indicador.
enum EstadoSemaforo { verde, ambar, rojo }

/// Sentido en el que mejora un indicador.
enum Sentido {
  /// Por ejemplo, disponibilidad o porcentaje de mensajes entregados.
  mayorEsMejor,

  /// Por ejemplo, latencia o cantidad de errores.
  menorEsMejor,
}

/// Objetivo de nivel de servicio (SLO) de un indicador.
class Slo {
  Slo({required this.umbral, required this.margen, required this.sentido}) {
    _exigirFinito(umbral, 'umbral');
    _exigirFinito(margen, 'margen');
    if (margen < 0) {
      throw ArgumentError.value(margen, 'margen', 'no puede ser negativo');
    }
  }

  final double umbral;
  final double margen;
  final Sentido sentido;

  /// Color del semáforo para el [valor] medido del indicador.
  EstadoSemaforo evaluar(double valor) {
    _exigirFinito(valor, 'valor');
    final holgura = _holgura(valor);
    if (holgura < 0) return EstadoSemaforo.rojo;
    if (holgura < margen) return EstadoSemaforo.ambar;
    return EstadoSemaforo.verde;
  }

  /// Distancia al umbral en la dirección en que mejora el indicador:
  /// positiva o cero si cumple, negativa si no cumple.
  double _holgura(double valor) {
    return switch (sentido) {
      Sentido.mayorEsMejor => valor - umbral,
      Sentido.menorEsMejor => umbral - valor,
    };
  }
}

void _exigirFinito(double numero, String nombre) {
  if (!numero.isFinite) {
    throw ArgumentError.value(numero, nombre, 'debe ser un número finito');
  }
}
