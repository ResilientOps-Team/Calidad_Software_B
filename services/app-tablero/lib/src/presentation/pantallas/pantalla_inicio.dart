import 'dart:async';

import 'package:app_tablero/src/domain/sesion.dart';
import 'package:app_tablero/src/presentation/comunes/roles.dart';
import 'package:app_tablero/src/presentation/navegacion/modulos.dart';
import 'package:material_ui/material_ui.dart';

/// Pantalla inicial: lista los módulos del tablero.
/// En APP-08 cada tarjeta abre su pantalla conectada al gateway.
class PantallaInicio extends StatelessWidget {
  const PantallaInicio({
    super.key,
    this.modulos = modulosTablero,
    this.sesion,
    this.alCerrarSesion,
    this.pantallas = const {},
  });

  final List<ModuloTablero> modulos;

  /// Pantalla de cada módulo ya conectado, por caso de uso (`CU-02`, ...).
  /// Un módulo sin pantalla todavía no se puede abrir.
  final Map<String, WidgetBuilder> pantallas;

  /// Usuario y rol que se muestran en la barra superior.
  final Sesion? sesion;

  /// Si no es `null`, la barra superior muestra el botón para salir.
  final VoidCallback? alCerrarSesion;

  @override
  Widget build(BuildContext context) {
    final actual = sesion;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Tablero de control'),
        actions: [
          if (actual != null)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 8),
              child: Center(
                child: Text('${actual.usuario} · ${nombreRol(actual.rol)}'),
              ),
            ),
          if (alCerrarSesion != null)
            IconButton(
              onPressed: alCerrarSesion,
              tooltip: 'Cerrar sesión',
              icon: const Icon(Icons.logout),
            ),
        ],
      ),
      body: ListView.separated(
        padding: const EdgeInsets.all(16),
        itemCount: modulos.length,
        separatorBuilder: (context, indice) => const SizedBox(height: 8),
        itemBuilder: (context, indice) {
          final modulo = modulos[indice];
          return _TarjetaModulo(
            modulo: modulo,
            pantalla: pantallas[modulo.casoDeUso],
          );
        },
      ),
    );
  }
}

class _TarjetaModulo extends StatelessWidget {
  const _TarjetaModulo({required this.modulo, this.pantalla});

  final ModuloTablero modulo;
  final WidgetBuilder? pantalla;

  @override
  Widget build(BuildContext context) {
    final abrir = pantalla;
    return Card(
      child: ListTile(
        leading: Icon(modulo.icono),
        title: Text(modulo.titulo),
        subtitle: Text(modulo.descripcion),
        trailing: Chip(label: Text(modulo.casoDeUso)),
        enabled: abrir != null,
        onTap: abrir == null
            ? null
            : () => unawaited(
                  Navigator.of(context).push(
                    MaterialPageRoute<void>(builder: abrir),
                  ),
                ),
      ),
    );
  }
}
