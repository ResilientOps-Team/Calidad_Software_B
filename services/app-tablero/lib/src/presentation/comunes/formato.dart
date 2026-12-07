/// [clave] de la API escrita para leerla: `dni_invalido` → `dni invalido`.
String legible(String clave) => clave.replaceAll('_', ' ');

/// [fecha] como `DD/MM/AAAA`, el formato de fecha que se usa en Perú.
String fechaCorta(DateTime fecha) {
  final dia = fecha.day.toString().padLeft(2, '0');
  final mes = fecha.month.toString().padLeft(2, '0');
  final anio = fecha.year.toString().padLeft(4, '0');
  return '$dia/$mes/$anio';
}

/// [valor], de 0 a 100, con un decimal: `87.5 %`.
String porcentaje(num valor) => '${valor.toStringAsFixed(1)} %';

/// La hora de [momento] como `HH:MM:SS`, en 24 horas.
String horaCorta(DateTime momento) {
  String dos(int numero) => numero.toString().padLeft(2, '0');
  return '${dos(momento.hour)}:${dos(momento.minute)}:${dos(momento.second)}';
}
