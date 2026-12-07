// Pruebas de contrato de la app como consumidora (APP-10).
//
// Cada interacción usa un repositorio real de la app, graba la petición que
// envía y valida esa petición y la respuesta esperada contra el openapi.yaml
// del proveedor. Si un proveedor cambia su contrato de forma incompatible con
// lo que la app usa, estas pruebas fallan en la CI de la app.

import 'package:flutter_test/flutter_test.dart';

import 'interacciones.dart';
import 'validador_openapi.dart';

void main() {
  final contratos = <String, ContratoOpenApi>{};
  ContratoOpenApi contrato(String servicio) => contratos.putIfAbsent(
        servicio,
        () => ContratoOpenApi.deServicio(servicio),
      );

  for (final interaccion in interacciones) {
    test('${interaccion.proveedor} · ${interaccion.descripcion}', () async {
      final cliente = ClienteGrabador(interaccion);

      await interaccion.usar(cliente);

      expect(cliente.peticiones, hasLength(1));
      final peticion = cliente.peticiones.single;
      final contratoProveedor = contrato(interaccion.proveedor);
      expect(
        contratoProveedor.validarPeticion(
          metodo: peticion.metodo,
          ruta: peticion.ruta,
          consulta: peticion.consulta,
          cuerpo: peticion.cuerpo,
        ),
        isEmpty,
        reason: 'La petición de la app no cumple el contrato.',
      );
      expect(
        contratoProveedor.validarRespuesta(
          metodo: peticion.metodo,
          ruta: peticion.ruta,
          status: interaccion.status,
          tipoContenido: interaccion.tipoContenido,
          cuerpo: interaccion.respuesta,
        ),
        isEmpty,
        reason: 'La respuesta que la app espera no cumple el contrato.',
      );
    });
  }

  group('un cambio incompatible en el contrato se detecta', () {
    test('falta un campo obligatorio en la respuesta', () {
      final roto = {...indicadoresProvincia}..remove('indicadores');

      expect(
        contrato('eventos-trazabilidad').validarRespuesta(
          metodo: 'GET',
          ruta: '/api/v1/indicadores',
          status: 200,
          tipoContenido: 'application/json',
          cuerpo: roto,
        ),
        contains('Falta respuesta.indicadores.'),
      );
    });

    test('un campo con otro tipo', () {
      final roto = {...reporteCalidad}..['duplicados'] = '250';

      expect(
        contrato('padron-ciudadano').validarRespuesta(
          metodo: 'GET',
          ruta: '/api/v1/calidad-datos',
          status: 200,
          tipoContenido: 'application/json',
          cuerpo: roto,
        ),
        contains('respuesta.duplicados: se esperaba integer.'),
      );
    });

    test('un parámetro de consulta que el contrato no define', () {
      expect(
        contrato('eventos-trazabilidad').validarPeticion(
          metodo: 'GET',
          ruta: '/api/v1/indicadores',
          consulta: {'nivel': 'pais'},
        ),
        contains('consulta.nivel: "pais" no está en '
            '[region, provincia, distrito].'),
      );
    });

    test('una ruta que el contrato no tiene', () {
      expect(
        () => contrato('notificaciones').validarPeticion(
          metodo: 'GET',
          ruta: '/api/v1/campanas',
        ),
        throwsStateError,
      );
    });

    test('un código de respuesta que el contrato no documenta', () {
      const esperado = 'eventos-trazabilidad no documenta el código 404 en '
          'GET /api/v1/indicadores.';

      expect(
        contrato('eventos-trazabilidad').validarRespuesta(
          metodo: 'GET',
          ruta: '/api/v1/indicadores',
          status: 404,
          tipoContenido: 'application/problem+json',
          cuerpo: const {'title': 'Not Found'},
        ),
        [esperado],
      );
    });
  });
}
