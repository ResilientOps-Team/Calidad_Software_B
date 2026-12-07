import 'package:app_tablero/src/domain/ciudadano.dart';
import 'package:flutter_test/flutter_test.dart';

RegistroFuente _registro(String fuente) => RegistroFuente(
      id: 'r-$fuente',
      fuente: fuente,
      codigoOrigen: '$fuente-0000001',
      importacionId: 'i-1',
      fechaImportacion: DateTime.utc(2026, 11, 30),
    );

Ciudadano _ciudadano({
  String? apellidoMaterno,
  List<RegistroFuente> fuentes = const [],
}) {
  return Ciudadano(
    id: 'c-1',
    nombres: 'ROSA ELENA',
    apellidoPaterno: 'QUISPE',
    apellidoMaterno: apellidoMaterno,
    fuentes: fuentes,
    creadoEn: DateTime.utc(2026, 11, 30),
  );
}

void main() {
  group('esDniValido', () {
    test('acepta 8 dígitos', () {
      expect(esDniValido('00000001'), isTrue);
      expect(esDniValido('45678912'), isTrue);
    });

    test('rechaza otro largo o caracteres que no son dígitos', () {
      for (final dni in ['', '1234567', '123456789', '1234567a', ' 1234567']) {
        expect(esDniValido(dni), isFalse, reason: dni);
      }
    });
  });

  group('nombreCompleto', () {
    test('une nombres y ambos apellidos', () {
      final ciudadano = _ciudadano(apellidoMaterno: 'MAMANI');

      expect(ciudadano.nombreCompleto, 'ROSA ELENA QUISPE MAMANI');
    });

    test('omite el apellido materno si no lo hay', () {
      expect(_ciudadano().nombreCompleto, 'ROSA ELENA QUISPE');
    });
  });

  test('fuentesDistintas no repite y ordena alfabéticamente', () {
    final ciudadano = _ciudadano(
      fuentes: [
        _registro('PRODUCE'),
        _registro('MINAGRI'),
        _registro('PRODUCE'),
      ],
    );

    expect(ciudadano.fuentesDistintas, ['MINAGRI', 'PRODUCE']);
  });

  test('un registro de fuente sin datos crudos tiene un mapa vacío', () {
    expect(_registro('MINSA').datos, isEmpty);
  });
}
