import 'package:app_tablero/src/domain/plataforma.dart';
import 'package:app_tablero/src/domain/semaforo.dart';
import 'package:flutter_test/flutter_test.dart';

List<Componente> _nodos(List<bool> enLinea) => [
      for (var i = 0; i < enLinea.length; i++)
        Componente(nombre: 'nodo-$i', enLinea: enLinea[i]),
    ];

EstadoPlataforma _conNodos(List<bool> enLinea) => EstadoPlataforma(
      servicios: const [Componente(nombre: 'gateway', enLinea: true)],
      nodos: _nodos(enLinea),
      slos: const [],
    );

void main() {
  group('Componente', () {
    test('en línea es verde y caído es rojo', () {
      expect(
        const Componente(nombre: 'padron', enLinea: true).semaforo,
        EstadoSemaforo.verde,
      );
      expect(
        const Componente(nombre: 'padron', enLinea: false).semaforo,
        EstadoSemaforo.rojo,
      );
    });
  });

  group('base de datos con 3 réplicas', () {
    test('verde con los 3 nodos', () {
      final estado = _conNodos([true, true, true]);

      expect(estado.baseDeDatos, EstadoSemaforo.verde);
      expect(estado.nodosEnLinea, 3);
    });

    test('ámbar si cae un nodo: queda el quórum de 2 de 3', () {
      final estado = _conNodos([true, false, true]);

      expect(estado.baseDeDatos, EstadoSemaforo.ambar);
      expect(estado.nodosEnLinea, 2);
    });

    test('rojo sin quórum', () {
      expect(_conNodos([false, false, true]).baseDeDatos, EstadoSemaforo.rojo);
      expect(_conNodos([false, false, false]).baseDeDatos, EstadoSemaforo.rojo);
    });

    test('sin nodos no hay semáforo', () {
      expect(_conNodos([]).baseDeDatos, isNull);
    });
  });

  group('vacío', () {
    test('sin servicios ni nodos', () {
      const estado = EstadoPlataforma(servicios: [], nodos: [], slos: []);

      expect(estado.vacio, isTrue);
    });

    test('con algún servicio o nodo no está vacío', () {
      expect(_conNodos([]).vacio, isFalse);
      expect(
        EstadoPlataforma(servicios: const [], nodos: _nodos([true]), slos: [])
            .vacio,
        isFalse,
      );
    });
  });

  group('semáforo del burn rate', () {
    test('verde hasta 1: gasta el presupuesto al ritmo permitido', () {
      expect(sloBurnRate.evaluar(0), EstadoSemaforo.verde);
      expect(sloBurnRate.evaluar(1), EstadoSemaforo.verde);
    });

    test('ámbar sobre 1 y hasta 14,4', () {
      expect(sloBurnRate.evaluar(1.5), EstadoSemaforo.ambar);
      expect(sloBurnRate.evaluar(14.4), EstadoSemaforo.ambar);
    });

    test('rojo sobre 14,4, el umbral de la alerta rápida', () {
      expect(sloBurnRate.evaluar(20), EstadoSemaforo.rojo);
    });
  });

  group('EstadoSlo', () {
    test('sin datos no tiene semáforo', () {
      const slo = EstadoSlo(nombre: 'x', objetivo: 'y', conDatos: false);

      expect(slo.semaforo, isNull);
    });

    test('una alerta activa lo pone en rojo', () {
      const slo = EstadoSlo(
        nombre: 'x',
        objetivo: 'y',
        conDatos: true,
        burnRate: 0.2,
        alertaActiva: true,
      );

      expect(slo.semaforo, EstadoSemaforo.rojo);
    });

    test('sin burn rate ni alerta cumple', () {
      const slo = EstadoSlo(nombre: 'x', objetivo: 'y', conDatos: true);

      expect(slo.semaforo, EstadoSemaforo.verde);
    });

    test('con burn rate usa su semáforo', () {
      const slo = EstadoSlo(
        nombre: 'x',
        objetivo: 'y',
        conDatos: true,
        burnRate: 3,
      );

      expect(slo.semaforo, EstadoSemaforo.ambar);
    });
  });

  group('slosDelModulo7', () {
    test('son los 4 SLOs en orden', () {
      final slos = slosDelModulo7(alertasActivas: {});

      expect(slos.map((slo) => slo.nombre), [
        'Disponibilidad del gateway',
        'Latencia de /api/v1/*',
        'Errores con un nodo caído',
        'Mensajes de campaña',
      ]);
    });

    test('sin tráfico, disponibilidad y latencia quedan sin datos', () {
      final slos = slosDelModulo7(alertasActivas: {});

      expect(slos[0].semaforo, isNull);
      expect(slos[1].semaforo, isNull);
      expect(slos[2].semaforo, EstadoSemaforo.verde);
      expect(slos[3].semaforo, isNull);
    });

    test('usa los burn rates y las alertas de cada SLO', () {
      final slos = slosDelModulo7(
        alertasActivas: {'cero-5xx-con-nodo-caido'},
        burnDisponibilidad: 0.5,
        burnLatencia: 20,
      );

      expect(slos[0].burnRate, 0.5);
      expect(slos[0].semaforo, EstadoSemaforo.verde);
      expect(slos[1].semaforo, EstadoSemaforo.rojo);
      expect(slos[2].alertaActiva, isTrue);
      expect(slos[2].semaforo, EstadoSemaforo.rojo);
    });

    test('las alertas de disponibilidad y latencia los ponen en rojo', () {
      final slos = slosDelModulo7(
        alertasActivas: {'disponibilidad-gateway', 'latencia-api'},
        burnDisponibilidad: 0.1,
        burnLatencia: 0.1,
      );

      expect(slos[0].semaforo, EstadoSemaforo.rojo);
      expect(slos[1].semaforo, EstadoSemaforo.rojo);
    });
  });
}
