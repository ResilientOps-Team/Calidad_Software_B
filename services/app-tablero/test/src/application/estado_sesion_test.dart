import 'dart:async';

import 'package:app_tablero/src/application/estado_sesion.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/domain/sesion.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';

class _RepositorioFalso extends Mock implements RepositorioSesion {}

final _ahora = DateTime.utc(2026, 12, 7, 10);

Sesion _sesion({DateTime? expiraEn}) => Sesion(
      usuario: 'ana',
      rol: Rol.autoridad,
      token: 'jwt-de-prueba',
      expiraEn: expiraEn ?? _ahora.add(const Duration(hours: 1)),
    );

/// Respuesta 400 del emisor de tokens (RFC 9457).
const _rechazo = ErrorApi(
  Problema(
    status: 400,
    title: 'Solicitud inválida',
    detail: 'El usuario no puede estar vacío',
    traceId: '4bf92f3577b34da6a3ce929d0e0e4736',
  ),
);

void main() {
  late _RepositorioFalso repositorio;
  late EstadoSesion estado;

  setUpAll(() => registerFallbackValue(Rol.operador));

  setUp(() {
    repositorio = _RepositorioFalso();
    estado = EstadoSesion(repositorio, reloj: () => _ahora);
  });

  void responder(Future<Sesion> Function() respuesta) {
    when(
      () => repositorio.iniciar(
        usuario: any(named: 'usuario'),
        rol: any(named: 'rol'),
      ),
    ).thenAnswer((_) => respuesta());
  }

  test('empieza sin sesión, sin token y sin error', () {
    expect(estado.sesion, isNull);
    expect(estado.token, isNull);
    expect(estado.error, isNull);
    expect(estado.cargando, isFalse);
  });

  test('inicia con el usuario sin espacios y el rol elegido', () async {
    responder(() async => _sesion());

    await estado.iniciar(usuario: '  ana ', rol: Rol.autoridad);

    verify(() => repositorio.iniciar(usuario: 'ana', rol: Rol.autoridad))
        .called(1);
    expect(estado.sesion?.usuario, 'ana');
    expect(estado.token, 'jwt-de-prueba');
    expect(estado.error, isNull);
  });

  test('avisa que carga mientras espera al emisor de tokens', () async {
    final respuesta = Completer<Sesion>();
    responder(() => respuesta.future);
    final cargando = <bool>[];
    estado.addListener(() => cargando.add(estado.cargando));

    final inicio = estado.iniciar(usuario: 'ana', rol: Rol.autoridad);
    expect(estado.cargando, isTrue);
    respuesta.complete(_sesion());
    await inicio;

    expect(estado.cargando, isFalse);
    expect(cargando, [true, false]);
  });

  test('guarda el problema si el gateway rechaza el pedido', () async {
    responder(() => Future<Sesion>.error(_rechazo));

    await estado.iniciar(usuario: 'ana', rol: Rol.autoridad);

    expect(estado.sesion, isNull);
    expect(estado.error, same(_rechazo.problema));
    expect(estado.cargando, isFalse);
  });

  test('un nuevo intento borra el error anterior', () async {
    responder(() => Future<Sesion>.error(_rechazo));
    await estado.iniciar(usuario: 'ana', rol: Rol.autoridad);
    responder(() async => _sesion());

    await estado.iniciar(usuario: 'ana', rol: Rol.autoridad);

    expect(estado.error, isNull);
    expect(estado.sesion, isNotNull);
  });

  test('una sesión vencida no entrega token', () async {
    responder(() async => _sesion(expiraEn: _ahora));

    await estado.iniciar(usuario: 'ana', rol: Rol.autoridad);

    expect(estado.sesion, isNull);
    expect(estado.token, isNull);
  });

  test('cerrar quita la sesión sin mostrar un error', () async {
    responder(() async => _sesion());
    await estado.iniciar(usuario: 'ana', rol: Rol.autoridad);

    estado.cerrar();

    expect(estado.sesion, isNull);
    expect(estado.error, isNull);
  });

  test('un 401 cierra la sesión y explica por qué', () async {
    responder(() async => _sesion());
    await estado.iniciar(usuario: 'ana', rol: Rol.autoridad);

    estado.expirar();

    expect(estado.sesion, isNull);
    expect(estado.token, isNull);
    expect(estado.error, sesionVencida);
  });

  test('avisa a las pantallas al cerrar y al expirar', () {
    var avisos = 0;
    estado
      ..addListener(() => avisos++)
      ..cerrar()
      ..expirar();

    expect(avisos, 2);
  });
}
