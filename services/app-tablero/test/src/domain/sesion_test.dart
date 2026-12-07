import 'package:app_tablero/src/domain/sesion.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  final sesion = Sesion(
    usuario: 'ana',
    rol: Rol.autoridad,
    token: 'jwt',
    expiraEn: DateTime.utc(2026, 12, 7, 12),
  );

  test('está vigente antes de expirar', () {
    expect(sesion.vigenteEn(DateTime.utc(2026, 12, 7, 11, 59)), isTrue);
  });

  test('deja de estar vigente al expirar', () {
    expect(sesion.vigenteEn(DateTime.utc(2026, 12, 7, 12)), isFalse);
    expect(sesion.vigenteEn(DateTime.utc(2026, 12, 8)), isFalse);
  });

  test('los roles son los del estándar de seguridad', () {
    expect(
      Rol.values.map((rol) => rol.name),
      ['operador', 'funcionario', 'autoridad'],
    );
  });
}
