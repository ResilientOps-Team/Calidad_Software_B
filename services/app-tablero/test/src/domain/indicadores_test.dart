import 'package:app_tablero/src/domain/indicadores.dart';
import 'package:flutter_test/flutter_test.dart';

const Indicadores _provincias = Indicadores(
  nivel: NivelGeografico.provincia,
  indicadores: [
    Indicador(codigo: '1301', nombre: 'TRUJILLO', totalEventos: 40),
    Indicador(codigo: '1302', nombre: 'ASCOPE', totalEventos: 15),
    Indicador(codigo: '2101', nombre: 'PUNO', totalEventos: 40),
    Indicador(codigo: '1312', nombre: 'VIRU', totalEventos: 5),
  ],
);

void main() {
  test('totalEventos suma todos los ubigeos', () {
    expect(_provincias.totalEventos, 100);
  });

  test('un nivel sin ubigeos suma 0', () {
    const vacio = Indicadores(nivel: NivelGeografico.region, indicadores: []);

    expect(vacio.totalEventos, 0);
  });

  group('dentroDe', () {
    test('deja solo los ubigeos con ese prefijo (C-05)', () {
      final laLibertad = _provincias.dentroDe('13');

      expect(
        laLibertad.indicadores.map((i) => i.nombre),
        ['TRUJILLO', 'ASCOPE', 'VIRU'],
      );
      expect(laLibertad.totalEventos, 60);
    });

    test('conserva el nivel y la fecha', () {
      final desde = DateTime(2026, 11);
      final conFecha = Indicadores(
        nivel: NivelGeografico.distrito,
        desde: desde,
        indicadores: const [],
      );

      final filtrado = conFecha.dentroDe('13');

      expect(filtrado.nivel, NivelGeografico.distrito);
      expect(filtrado.desde, desde);
    });

    test('un prefijo sin coincidencias deja la lista vacía', () {
      expect(_provincias.dentroDe('99').indicadores, isEmpty);
    });
  });

  test('ordenadosPorTotal va de mayor a menor y desempata por nombre', () {
    expect(
      _provincias.ordenadosPorTotal.map((i) => i.nombre),
      ['PUNO', 'TRUJILLO', 'ASCOPE', 'VIRU'],
    );
  });

  test('ordenadosPorTotal no cambia la lista original', () {
    final ordenados = _provincias.ordenadosPorTotal;

    expect(ordenados.first.nombre, 'PUNO');
    expect(_provincias.indicadores.first.nombre, 'TRUJILLO');
  });

  test('estaDentroDe compara el prefijo del ubigeo', () {
    const distrito = Indicador(
      codigo: '130101',
      nombre: 'TRUJILLO',
      totalEventos: 1,
    );

    expect(distrito.estaDentroDe('13'), isTrue);
    expect(distrito.estaDentroDe('1301'), isTrue);
    expect(distrito.estaDentroDe('1302'), isFalse);
    expect(distrito.porTipo, isEmpty);
    expect(distrito.porTurno, isEmpty);
  });
}
