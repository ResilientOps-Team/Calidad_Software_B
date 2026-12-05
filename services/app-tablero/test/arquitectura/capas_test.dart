import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

/// Capas que cada capa no puede importar (RNF-APP-22 de
/// docs/criterios-calidad-costos/requisitos-servicios/g5-app-tablero.md).
const reglas = <String, Set<String>>{
  'domain': {'flutter', 'application', 'api', 'presentation'},
  'application': {'api', 'presentation'},
  'api': {'presentation'},
};

final _directiva = RegExp(
  r'''^\s*(?:import|export)\s+['"]([^'"]+)['"]''',
  multiLine: true,
);

final _rutaCapa = RegExp(r'lib[\\/]src[\\/](\w+)[\\/]');

/// Capa a la que apunta [uri] desde el archivo [origen], o `null` si es
/// una dependencia externa.
String? capaDestino(String origen, String uri) {
  if (uri.startsWith('package:flutter/')) return 'flutter';
  if (uri.startsWith('package:app_tablero/src/')) return uri.split('/')[2];
  if (uri.startsWith('package:') || uri.startsWith('dart:')) return null;
  final destino = File(origen).absolute.uri.resolve(uri).toFilePath();
  return _rutaCapa.firstMatch(destino)?.group(1);
}

/// Importaciones prohibidas que hay dentro de `lib/src/<capa>`.
List<String> violaciones(String capa, Set<String> prohibidas) {
  final carpeta = Directory('lib/src/$capa');
  if (!carpeta.existsSync()) return const [];

  final encontradas = <String>[];
  final archivos = carpeta.listSync(recursive: true).whereType<File>();
  for (final archivo in archivos.where((a) => a.path.endsWith('.dart'))) {
    final codigo = archivo.readAsStringSync();
    for (final directiva in _directiva.allMatches(codigo)) {
      final uri = directiva.group(1)!;
      if (prohibidas.contains(capaDestino(archivo.path, uri))) {
        encontradas.add('${archivo.path} -> $uri');
      }
    }
  }
  return encontradas;
}

void main() {
  group('capaDestino', () {
    const origen = 'lib/src/domain/semaforo.dart';

    test('reconoce las importaciones de Flutter', () {
      expect(capaDestino(origen, 'package:flutter/material.dart'), 'flutter');
    });

    test('reconoce la capa en importaciones del paquete', () {
      expect(
        capaDestino(origen, 'package:app_tablero/src/api/cliente.dart'),
        'api',
      );
    });

    test('resuelve importaciones relativas', () {
      expect(capaDestino(origen, '../application/estado.dart'), 'application');
    });

    test('ignora dart: y paquetes externos', () {
      expect(capaDestino(origen, 'dart:io'), isNull);
      expect(capaDestino(origen, 'package:http/http.dart'), isNull);
    });
  });

  group('dependencias entre capas', () {
    for (final regla in reglas.entries) {
      test('${regla.key} no importa ${regla.value.join(', ')}', () {
        expect(violaciones(regla.key, regla.value), isEmpty);
      });
    }
  });
}
