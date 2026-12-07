import 'package:app_tablero/src/presentation/app.dart';
import 'package:flutter/semantics.dart';
import 'package:material_ui/material_ui.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  // Flutter web dibuja en un canvas: sin el árbol de semántica, los lectores de pantalla y
  // Lighthouse no ven ningún elemento (RNF-APP-07, APP-18).
  SemanticsBinding.instance.ensureSemantics();
  runApp(const AppTablero());
}
