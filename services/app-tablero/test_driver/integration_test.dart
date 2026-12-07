import 'package:integration_test/integration_test_driver.dart';

/// Lado de `flutter drive` de las pruebas E2E (APP-11): recibe el resultado
/// de los escenarios que corren en Chrome y guarda los tiempos medidos en
/// build/integration_response_data.json, aunque algún escenario falle.
Future<void> main() => integrationDriver(writeResponseOnFailure: true);
