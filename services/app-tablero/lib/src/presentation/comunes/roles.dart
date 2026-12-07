import 'package:app_tablero/src/domain/sesion.dart';

/// Nombre del [rol] para mostrar en pantalla.
String nombreRol(Rol rol) {
  return switch (rol) {
    Rol.operador => 'Operador',
    Rol.funcionario => 'Funcionario',
    Rol.autoridad => 'Autoridad',
  };
}
