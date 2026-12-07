import 'package:app_tablero/src/presentation/navegacion/modulos.dart';
import 'package:material_ui/material_ui.dart';

/// Pantalla inicial: lista los módulos del tablero.
/// En APP-08 cada tarjeta abre su pantalla conectada al gateway.
class PantallaInicio extends StatelessWidget {
  const PantallaInicio({super.key, this.modulos = modulosTablero});

  final List<ModuloTablero> modulos;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Tablero de control')),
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
