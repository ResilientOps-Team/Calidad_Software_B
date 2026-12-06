import 'package:flutter/material.dart';

void main() => runApp(const EjemploApp());

/// App mínima: solo comprueba que la imagen compila y sirve Flutter web.
class EjemploApp extends StatelessWidget {
  const EjemploApp({super.key});

  @override
  Widget build(BuildContext context) {
    return const MaterialApp(
      home: Scaffold(body: Center(child: Text('ATED-Perú'))),
    );
  }
}
