import 'package:app_tablero/src/presentation/app.dart';
import 'package:flutter/semantics.dart';
import 'package:material_ui/material_ui.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  // Flutter web dibuja en un canvas: sin el árbol de semántica, ni los
  // lectores de pantalla ni Lighthouse ven ningún elemento (RNF-APP-07).
  SemanticsBinding.instance.ensureSemantics();
  runApp(const AppTablero());
}
