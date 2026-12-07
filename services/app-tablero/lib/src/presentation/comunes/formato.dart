/// [fecha] como `DD/MM/AAAA`, el formato de fecha que se usa en Perú.
String fechaCorta(DateTime fecha) {
  final dia = fecha.day.toString().padLeft(2, '0');
  final mes = fecha.month.toString().padLeft(2, '0');
  final anio = fecha.year.toString().padLeft(4, '0');
  return '$dia/$mes/$anio';
}
