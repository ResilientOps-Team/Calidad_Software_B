import 'package:flutter_test/flutter_test.dart';

import 'validador_openapi.dart';

const String _uuid = '7c9e6679-7425-40de-944b-e07fc1f90ae7';

/// Contrato mínimo con cada palabra clave que soporta el validador.
final ContratoOpenApi _contrato = ContratoOpenApi('prueba', {
  'openapi': '3.1.0',
  'paths': {
    '/api/v1/cosas': {
      'get': {
        'parameters': [
          {r'$ref': '#/components/parameters/Traceparent'},
          {
            'name': 'pagina',
            'in': 'query',
            'schema': {'type': 'integer', 'minimum': 1},
          },
          {
            'name': 'tipo',
            'in': 'query',
            'required': true,
            'schema': {r'$ref': '#/components/schemas/Tipo'},
          },
        ],
        'responses': {
          '200': {
            'description': 'Lista',
            'content': {
              'application/json': {
                'schema': {
                  'type': 'array',
                  'minItems': 1,
                  'maxItems': 2,
                  'items': {r'$ref': '#/components/schemas/Cosa'},
                },
              },
            },
          },
          'default': {r'$ref': '#/components/responses/Error'},
        },
      },
      'post': {
        'requestBody': {
          'content': {
            'application/json': {
              'schema': {r'$ref': '#/components/schemas/Cosa'},
            },
          },
        },
        'responses': {
          '201': {'description': 'Creada'},
        },
      },
    },
    '/api/v1/cosas/{id}': {
      'get': {
        'parameters': [
          {
            'name': 'id',
            'in': 'path',
            'required': true,
            'schema': {'type': 'string', 'format': 'uuid'},
          },
        ],
        'responses': {
          '200': {
            'description': 'Una cosa',
            'content': {
              'application/json': {
                'schema': {r'$ref': '#/components/schemas/Cosa'},
              },
            },
          },
        },
      },
    },
  },
  'components': {
    'parameters': {
      'Traceparent': {
        'name': 'traceparent',
        'in': 'header',
        'required': true,
        'schema': {'type': 'string'},
      },
    },
    'responses': {
      'Error': {
        'description': 'Error',
        'content': {
          'application/problem+json': {
            'schema': {
              'type': 'object',
              'required': ['title'],
              'properties': {
                'title': {'type': 'string'},
              },
            },
          },
        },
      },
    },
    'schemas': {
      'Tipo': {
        'type': 'string',
        'enum': ['a', 'b'],
      },
      'Cosa': {
        'type': 'object',
        'additionalProperties': false,
        'required': ['id', 'nombre'],
        'properties': {
          'id': {'type': 'string', 'format': 'uuid'},
          'nombre': {'type': 'string', 'minLength': 1, 'maxLength': 5},
          'codigo': {
            'type': ['string', 'null'],
            'pattern': r'^[0-9]{2}$',
          },
          'nota': {'type': 'string', 'nullable': true},
          'fecha': {'type': 'string', 'format': 'date'},
          'creada': {'type': 'string', 'format': 'date-time'},
          'peso': {'type': 'number', 'minimum': 0, 'maximum': 10},
          'activa': {'type': 'boolean'},
          'dni': {
            'oneOf': [
              {'type': 'string', 'pattern': r'^[0-9]{8}$'},
              {'type': 'null'},
            ],
          },
          'conteos': {
            'type': 'object',
            'additionalProperties': {'type': 'integer'},
          },
          'libre': {'type': 'object'},
        },
      },
    },
  },
});

List<String> _cosa(Map<String, Object?> campos) => _contrato.validar(
      {'id': _uuid, 'nombre': 'uno', ...campos},
      const {r'$ref': '#/components/schemas/Cosa'},
    );

void main() {
  group('esquemas', () {
    test('un objeto que cumple todo no tiene errores', () {
      expect(
        _cosa({
          'codigo': '07',
          'nota': null,
          'fecha': '2026-12-07',
          'creada': '2026-12-07T10:00:00Z',
          'peso': 2.5,
          'activa': true,
          'dni': '00000001',
          'conteos': {'a': 1},
          'libre': {'x': 'y'},
        }),
        isEmpty,
      );
    });

    test('valores null permitidos por type o por nullable', () {
      expect(_cosa({'codigo': null, 'nota': null, 'dni': null}), isEmpty);
    });

    test('campos obligatorios y campos que el contrato no define', () {
      expect(
        _contrato.validar(
          {'nombre': 'uno', 'extra': 1},
          const {r'$ref': '#/components/schemas/Cosa'},
        ),
        [r'Falta $.id.', r'$.extra: el contrato no define este campo.'],
      );
    });

    test('tipos', () {
      expect(_cosa({'nombre': 1}), [r'$.nombre: se esperaba string.']);
      expect(_cosa({'activa': 'si'}), [r'$.activa: se esperaba boolean.']);
      expect(_cosa({'peso': '2'}), [r'$.peso: se esperaba number.']);
      expect(_cosa({'conteos': []}), [r'$.conteos: se esperaba object.']);
      expect(
        _cosa({'codigo': 7}),
        [r'$.codigo: se esperaba string o null.'],
      );
    });

    test('textos: largo, patrón y formatos', () {
      expect(
        _cosa({'nombre': ''}),
        [r'$.nombre: tiene menos de 1 caracteres.'],
      );
      expect(
        _cosa({'nombre': 'demasiado'}),
        [r'$.nombre: tiene más de 5 caracteres.'],
      );
      expect(
        _cosa({'codigo': '7'}),
        [r'$.codigo: "7" no cumple el patrón ^[0-9]{2}$.'],
      );
      expect(
        _cosa({'id': 'no-uuid'}),
        [r'$.id: "no-uuid" no tiene el formato uuid.'],
      );
      expect(
        _cosa({'fecha': '07/12/2026'}),
        [r'$.fecha: "07/12/2026" no tiene el formato date.'],
      );
      expect(
        _cosa({'creada': '2026-12-07'}),
        [r'$.creada: "2026-12-07" no tiene el formato date-time.'],
      );
    });

    test('números: mínimo y máximo', () {
      expect(_cosa({'peso': -1}), [r'$.peso: -1 es menor que 0.']);
      expect(_cosa({'peso': 11}), [r'$.peso: 11 es mayor que 10.']);
    });

    test('mapas con additionalProperties', () {
      expect(
        _cosa({
          'conteos': {'a': 'uno'},
        }),
        [r'$.conteos.a: se esperaba integer.'],
      );
    });

    test('oneOf exige cumplir exactamente una opción', () {
      expect(_cosa({'dni': '123'}), [r'$.dni: cumple 0 opciones de oneOf.']);
    });

    test('una palabra clave no soportada es un error', () {
      expect(
        _contrato.validar(1, const {
          'allOf': [
            {'type': 'integer'},
          ],
        }),
        [r'$: el validador no soporta "allOf".'],
      );
    });

    test('un enum fuera de los valores permitidos', () {
      expect(
        _contrato.validar('c', const {r'$ref': '#/components/schemas/Tipo'}),
        [r'$: "c" no está en [a, b].'],
      );
    });
  });

  group('peticiones', () {
    test('una petición correcta, sin contar las cabeceras', () {
      expect(
        _contrato.validarPeticion(
          metodo: 'GET',
          ruta: '/api/v1/cosas',
          consulta: {'tipo': 'a', 'pagina': '2'},
        ),
        isEmpty,
      );
    });

    test('parámetros de consulta: obligatorio, desconocido y tipo', () {
      expect(
        _contrato.validarPeticion(
          metodo: 'GET',
          ruta: '/api/v1/cosas',
          consulta: {'pagina': '0', 'orden': 'x'},
        ),
        [
          'consulta.pagina: 0 es menor que 1.',
          'Falta el parámetro tipo.',
          'El contrato no define el parámetro orden.',
        ],
      );
    });

    test('parámetros de ruta', () {
      expect(
        _contrato.validarPeticion(metodo: 'get', ruta: '/api/v1/cosas/$_uuid'),
        isEmpty,
      );
      expect(
        _contrato.validarPeticion(metodo: 'GET', ruta: '/api/v1/cosas/abc'),
        ['ruta.id: "abc" no tiene el formato uuid.'],
      );
    });

    test('el cuerpo se valida contra el requestBody', () {
      expect(
        _contrato.validarPeticion(
          metodo: 'POST',
          ruta: '/api/v1/cosas',
          cuerpo: {'id': _uuid, 'nombre': 'uno'},
        ),
        isEmpty,
      );
      expect(
        _contrato.validarPeticion(
          metodo: 'POST',
          ruta: '/api/v1/cosas',
          cuerpo: {'id': _uuid},
        ),
        ['Falta cuerpo.nombre.'],
      );
    });

    test('un cuerpo donde la operación no recibe ninguno', () {
      expect(
        _contrato.validarPeticion(
          metodo: 'GET',
          ruta: '/api/v1/cosas/$_uuid',
          cuerpo: {'x': 1},
        ),
        ['/api/v1/cosas/{id} no recibe cuerpo.'],
      );
    });

    test('una operación que no existe', () {
      expect(
        () => _contrato.validarPeticion(
          metodo: 'DELETE',
          ruta: '/api/v1/cosas',
        ),
        throwsStateError,
      );
      expect(
        () => _contrato.validarPeticion(metodo: 'GET', ruta: '/otra'),
        throwsStateError,
      );
    });
  });

  group('respuestas', () {
    test('una respuesta correcta', () {
      expect(
        _contrato.validarRespuesta(
          metodo: 'GET',
          ruta: '/api/v1/cosas',
          status: 200,
          tipoContenido: 'application/json',
          cuerpo: [
            {'id': _uuid, 'nombre': 'uno'},
          ],
        ),
        isEmpty,
      );
    });

    test('listas: mínimo, máximo y cada elemento', () {
      expect(
        _contrato.validarRespuesta(
          metodo: 'GET',
          ruta: '/api/v1/cosas',
          status: 200,
          tipoContenido: 'application/json',
          cuerpo: <Object?>[],
        ),
        ['respuesta: tiene menos de 1 elementos.'],
      );
      expect(
        _contrato.validarRespuesta(
          metodo: 'GET',
          ruta: '/api/v1/cosas',
          status: 200,
          tipoContenido: 'application/json',
          cuerpo: [
            {'id': _uuid, 'nombre': 'uno'},
            {'id': _uuid, 'nombre': 'dos'},
            {'id': _uuid},
          ],
        ),
        [
          'respuesta: tiene más de 2 elementos.',
          'Falta respuesta[2].nombre.',
        ],
      );
    });

    test('un código no documentado usa la respuesta default', () {
      expect(
        _contrato.validarRespuesta(
          metodo: 'GET',
          ruta: '/api/v1/cosas',
          status: 503,
          tipoContenido: 'application/problem+json',
          cuerpo: const {'title': 'Service Unavailable'},
        ),
        isEmpty,
      );
    });

    test('un código sin respuesta documentada ni default', () {
      expect(
        _contrato.validarRespuesta(
          metodo: 'GET',
          ruta: '/api/v1/cosas/$_uuid',
          status: 404,
          tipoContenido: 'application/json',
          cuerpo: null,
        ),
        ['prueba no documenta el código 404 en GET /api/v1/cosas/{id}.'],
      );
    });

    test('un tipo de contenido no documentado', () {
      const esperado = 'prueba no documenta application/json para 201 en '
          'POST /api/v1/cosas.';

      expect(
        _contrato.validarRespuesta(
          metodo: 'POST',
          ruta: '/api/v1/cosas',
          status: 201,
          tipoContenido: 'application/json',
          cuerpo: null,
        ),
        [esperado],
      );
    });
  });

  test('una referencia externa no se admite', () {
    expect(
      () => _contrato.validar(1, const {r'$ref': 'otro.yaml#/Cosa'}),
      throwsStateError,
    );
  });

  test('un contrato real se lee desde services/', () {
    final contrato = ContratoOpenApi.deServicio('notificaciones');

    expect(contrato.nombre, 'notificaciones');
    expect(
      contrato.validarPeticion(
        metodo: 'GET',
        ruta: '/api/v1/campanas/$_uuid',
      ),
      isEmpty,
    );
  });
}
