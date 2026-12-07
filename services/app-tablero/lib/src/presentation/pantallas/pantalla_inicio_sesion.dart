import 'dart:async';

import 'package:app_tablero/src/application/estado_sesion.dart';
import 'package:app_tablero/src/domain/sesion.dart';
import 'package:app_tablero/src/presentation/comunes/roles.dart';
import 'package:app_tablero/src/presentation/comunes/tarjeta_error.dart';
import 'package:material_ui/material_ui.dart';

/// Inicio de sesión con el JWT de desarrollo del gateway (APP-08).
///
/// El usuario escribe su nombre y elige su rol. Mientras espera, el botón
/// muestra el progreso; si el gateway rechaza el pedido, se ve el error con
/// su traza.
class PantallaInicioSesion extends StatefulWidget {
  const PantallaInicioSesion({required this.estado, super.key});

  final EstadoSesion estado;

  @override
  State<PantallaInicioSesion> createState() => _PantallaInicioSesionState();
}

class _PantallaInicioSesionState extends State<PantallaInicioSesion> {
  final _formulario = GlobalKey<FormState>();
  final _usuario = TextEditingController();
  Rol _rol = Rol.funcionario;

  @override
  void dispose() {
    _usuario.dispose();
    super.dispose();
  }

  Future<void> _ingresar() async {
    if (!(_formulario.currentState?.validate() ?? false)) return;
    await widget.estado.iniciar(usuario: _usuario.text, rol: _rol);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Iniciar sesión')),
      body: ListenableBuilder(
        listenable: widget.estado,
        builder: (context, _) => _formularioDeIngreso(context),
      ),
    );
  }

  Widget _formularioDeIngreso(BuildContext context) {
    final cargando = widget.estado.cargando;
    final error = widget.estado.error;
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 420),
        child: Form(
          key: _formulario,
          child: ListView(
            shrinkWrap: true,
            padding: const EdgeInsets.all(24),
            children: [
              const Text('Escribe tu usuario y elige tu rol para entrar.'),
              const SizedBox(height: 16),
              TextFormField(
                controller: _usuario,
                enabled: !cargando,
                decoration: const InputDecoration(labelText: 'Usuario'),
                autofillHints: const [AutofillHints.username],
                textInputAction: TextInputAction.done,
                validator: _validarUsuario,
                onFieldSubmitted: (_) => unawaited(_ingresar()),
              ),
              const SizedBox(height: 16),
              Text('Rol', style: Theme.of(context).textTheme.labelLarge),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                children: [
                  for (final rol in Rol.values)
                    ChoiceChip(
                      label: Text(nombreRol(rol)),
                      selected: rol == _rol,
                      onSelected:
                          cargando ? null : (_) => setState(() => _rol = rol),
                    ),
                ],
              ),
              const SizedBox(height: 24),
              if (error != null)
                Padding(
                  padding: const EdgeInsets.only(bottom: 16),
                  child: TarjetaError(problema: error),
                ),
              FilledButton(
                onPressed: cargando ? null : _ingresar,
                child: cargando
                    ? const SizedBox.square(
                        dimension: 20,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          semanticsLabel: 'Ingresando',
                        ),
                      )
                    : const Text('Ingresar'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

String? _validarUsuario(String? valor) {
  if ((valor ?? '').trim().isEmpty) return 'Escribe tu usuario.';
  return null;
}
