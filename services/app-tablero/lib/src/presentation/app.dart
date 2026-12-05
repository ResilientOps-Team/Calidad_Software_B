import 'package:app_tablero/src/presentation/pantallas/pantalla_inicio.dart';
import 'package:flutter/material.dart';

/// Raíz de la aplicación: título, tema y pantalla inicial.
class AppTablero extends StatelessWidget {
  const AppTablero({super.key});

  static const titulo = 'ATED-Perú · Tablero de control';

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: titulo,
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF8C1D18)),
        useMaterial3: true,
      ),
      home: const PantallaInicio(),
    );
  }
}
