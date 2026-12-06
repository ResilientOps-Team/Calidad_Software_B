/// Código mínimo para comprobar el workflow reutilizable de Flutter.
String saludo(String? nombre) {
  final limpio = nombre?.trim() ?? '';
  if (limpio.isEmpty) {
    return 'Hola';
  }
  return 'Hola, $limpio';
}
