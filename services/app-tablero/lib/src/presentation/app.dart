import 'package:app_tablero/src/api/repositorio_padron_http.dart';
import 'package:app_tablero/src/api/repositorio_sesion_http.dart';
import 'package:app_tablero/src/application/estado_sesion.dart';
import 'package:app_tablero/src/application/repositorios.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_calidad_datos.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_inicio.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_inicio_sesion.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_padron.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:material_ui/material_ui.dart';

/// Raíz de la aplicación: título, tema y la pantalla según la sesión.
///
/// Sin sesión vigente muestra el inicio de sesión; con ella, los módulos.
/// Un 401 del gateway cierra la sesión, cierra la pantalla abierta y vuelve
/// al inicio (RNF-APP-19).
class AppTablero extends StatefulWidget {
  /// Sin [sesion] ni [padron], la app crea los suyos contra el gateway; las
  /// pruebas pasan un [EstadoSesion] y un [RepositorioPadron] falsos.
  const AppTablero({super.key, this.sesion, this.padron});

  static const titulo = 'ATED-Perú · Tablero de control';

  final EstadoSesion? sesion;
  final RepositorioPadron? padron;

  @override
  State<AppTablero> createState() => _AppTableroState();
}

class _AppTableroState extends State<AppTablero> {
  final _navegador = GlobalKey<NavigatorState>();

  /// Cliente del chasis contra el gateway, que sirve la app y las APIs en el
  /// mismo origen: el JWT sale de la sesión y un 401 la cierra.
  late final ClienteAted _cliente = ClienteAted(
    base: Uri.base,
    registro: RegistroJson(
      const IdentidadServicio(servicio: 'app-tablero', version: '0.1.0'),
    ),
    token: _token,
    alNoAutorizado: _noAutorizado,
  );

  late final EstadoSesion _sesion =
      widget.sesion ?? EstadoSesion(RepositorioSesionHttp(_cliente));

  late final RepositorioPadron _padron =
      widget.padron ?? RepositorioPadronHttp(_cliente);

  @override
  void initState() {
    super.initState();
    _sesion.addListener(_alCambiarSesion);
  }

  String? _token() => _sesion.token;

  void _noAutorizado() => _sesion.expirar();

  /// Sin sesión, cierra las pantallas abiertas para volver al inicio.
  void _alCambiarSesion() {
    if (_sesion.sesion != null) return;
    _navegador.currentState?.popUntil((ruta) => ruta.isFirst);
  }

  @override
  void dispose() {
    _sesion.removeListener(_alCambiarSesion);
    if (widget.sesion == null) _sesion.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: AppTablero.titulo,
      navigatorKey: _navegador,
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF8C1D18)),
      ),
      home: ListenableBuilder(
        listenable: _sesion,
        builder: (context, _) {
          final sesion = _sesion.sesion;
          if (sesion == null) return PantallaInicioSesion(estado: _sesion);
          return PantallaInicio(
            sesion: sesion,
            alCerrarSesion: _sesion.cerrar,
            pantallas: {
              'CU-02': (context) => PantallaPadron(repositorio: _padron),
              'CU-03': (context) => PantallaCalidadDatos(repositorio: _padron),
            },
          );
        },
      ),
    );
  }
}
