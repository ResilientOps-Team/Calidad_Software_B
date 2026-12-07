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
  });

  final List<ModuloTablero> modulos;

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
          return _TarjetaModulo(modulo: modulos[indice]);
        },
      ),
    );
  }
}

class _TarjetaModulo extends StatelessWidget {
  const _TarjetaModulo({required this.modulo});

  final ModuloTablero modulo;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: ListTile(
        leading: Icon(modulo.icono),
        title: Text(modulo.titulo),
        subtitle: Text(modulo.descripcion),
        trailing: Chip(label: Text(modulo.casoDeUso)),
      ),
    );
  }
}
