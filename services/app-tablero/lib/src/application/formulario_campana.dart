/// Arma una campaña a partir de lo que el usuario escribe en el formulario
/// (CU-06). Vivía en la pantalla; aquí se prueba sin widgets (APP-15).
library;

import 'package:app_tablero/src/domain/campana.dart';

/// Regiones de [texto] separadas por comas, sin espacios a los lados y en
/// mayúsculas, como las guarda el padrón. Ignora los tramos vacíos.
List<String> separarRegiones(String texto) {
  return [
    for (final region in texto.split(','))
      if (region.trim().isNotEmpty) region.trim().toUpperCase(),
  ];
}

/// Campaña lista para enviar, con los textos sin espacios a los lados y las
/// [regiones] separadas con [separarRegiones].
NuevaCampana armarCampana({
  required String nombre,
  required String plantilla,
  required String cultivo,
  required String regiones,
}) {
  return NuevaCampana(
    nombre: nombre.trim(),
    plantilla: plantilla.trim(),
    criterios: CriteriosSegmentacion(
      cultivo: cultivo.trim(),
      regiones: separarRegiones(regiones),
    ),
  );
}
