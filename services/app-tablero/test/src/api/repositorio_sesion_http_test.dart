import 'dart:convert';

import 'package:app_tablero/src/api/repositorio_sesion_http.dart';
import 'package:app_tablero/src/domain/sesion.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';

class _ClienteFalso extends Mock implements ClienteAted {}

/// Respuesta de `POST /auth/token` del emisor de tokens (PLT-15).
RespuestaApi _token() => RespuestaApi(
      status: 200,
      json: jsonDecode(
        jsonEncode({
          'access_token': 'eyJhbGciOiJIUzI1NiJ9.prueba.firma',
          'token_type': 'Bearer',
          'expires_in': 3600,
          'roles': ['operador', 'funcionario', 'autoridad'],
        }),
      ),
      traceId: '4bf92f3577b34da6a3ce929d0e0e4736',
    );

void main() {
  late _ClienteFalso cliente;

  setUp(() {
    cliente = _ClienteFalso();
    when(() => cliente.post('/auth/token', cuerpo: any(named: 'cuerpo')))
        .thenAnswer((_) async => _token());
  });

  test('pide el token con el usuario y el rol', () async {
    await RepositorioSesionHttp(cliente).iniciar(
      usuario: 'ana',
      rol: Rol.autoridad,
    );

    final cuerpo = verify(
      () => cliente.post('/auth/token', cuerpo: captureAny(named: 'cuerpo')),
    ).captured.single;
    expect(cuerpo, {'usuario': 'ana', 'rol': 'autoridad'});
  });

  test('la sesión vence según expires_in', () async {
    final ahora = DateTime.utc(2026, 12, 7, 10);
    final repositorio = RepositorioSesionHttp(cliente, reloj: () => ahora);

    final sesion = await repositorio.iniciar(usuario: 'ana', rol: Rol.operador);

    expect(sesion.usuario, 'ana');
    expect(sesion.rol, Rol.operador);
    expect(sesion.token, 'eyJhbGciOiJIUzI1NiJ9.prueba.firma');
    expect(sesion.expiraEn, DateTime.utc(2026, 12, 7, 11));
  });

  test('sin reloj usa la hora actual', () async {
    final antes = DateTime.now();

    final sesion = await RepositorioSesionHttp(cliente).iniciar(
      usuario: 'ana',
      rol: Rol.funcionario,
    );

    expect(sesion.vigenteEn(antes), isTrue);
    expect(sesion.vigenteEn(antes.add(const Duration(hours: 2))), isFalse);
  });

  test('una respuesta sin token es ErrorApi', () async {
    when(() => cliente.post('/auth/token', cuerpo: any(named: 'cuerpo')))
        .thenAnswer(
      (_) async => const RespuestaApi(
        status: 200,
        json: {'token_type': 'Bearer'},
        traceId: '4bf92f3577b34da6a3ce929d0e0e4736',
      ),
    );

    await expectLater(
      RepositorioSesionHttp(cliente).iniciar(usuario: 'ana', rol: Rol.operador),
      throwsA(isA<ErrorApi>()),
    );
  });
}
