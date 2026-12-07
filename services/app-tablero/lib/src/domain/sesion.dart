/// Sesión del usuario con el JWT de desarrollo del gateway.
///
/// El emisor de tokens (`POST /auth/token`, PLT-15) entrega un JWT para un
/// usuario y un rol.
library;

/// Roles del sistema (estándar de seguridad del chasis).
enum Rol { operador, funcionario, autoridad }

class Sesion {
  const Sesion({
    required this.usuario,
    required this.rol,
    required this.token,
    required this.expiraEn,
  });

  final String usuario;
  final Rol rol;

  /// JWT para la cabecera `Authorization: Bearer`. No se muestra ni se
  /// escribe en los logs.
  final String token;

  final DateTime expiraEn;

  /// `true` si el token sigue vigente en el momento [ahora].
  bool vigenteEn(DateTime ahora) => ahora.isBefore(expiraEn);
}
