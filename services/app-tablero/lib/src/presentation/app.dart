import 'package:app_tablero/src/api/repositorio_sesion_http.dart';
import 'package:app_tablero/src/application/estado_sesion.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_inicio.dart';
import 'package:app_tablero/src/presentation/pantallas/pantalla_inicio_sesion.dart';
import 'package:ated_chasis/ated_chasis.dart';
import 'package:material_ui/material_ui.dart';

/// Raíz de la aplicación: título, tema y la pantalla según la sesión.
///
/// Sin sesión vigente muestra el inicio de sesión; con ella, los módulos.
/// Un 401 del gateway cierra la sesión y vuelve al inicio (RNF-APP-19).
class AppTablero extends StatefulWidget {
  /// Sin [sesion], la app crea la suya contra el gateway; las pruebas pasan
  /// un [EstadoSesion] con un repositorio falso.
  const AppTablero({super.key, this.sesion});

  static const titulo = 'ATED-Perú · Tablero de control';

  final EstadoSesion? sesion;

  @override
  State<AppTablero> createState() => _AppTableroState();
}

class _AppTableroState extends State<AppTablero> {
  late final EstadoSesion _sesion = widget.sesion ?? _crearSesion();

  /// Cliente del chasis contra el gateway, que sirve la app y las APIs en el
  /// mismo origen: el JWT sale de la sesión y un 401 la cierra.
  EstadoSesion _crearSesion() {
    final cliente = ClienteAted(
      base: Uri.base,
      registro: RegistroJson(
        const IdentidadServicio(servicio: 'app-tablero', version: '0.1.0'),
      ),
      token: _token,
      alNoAutorizado: _noAutorizado,
    );
    return EstadoSesion(RepositorioSesionHttp(cliente));
  }

  String? _token() => _sesion.token;

  void _noAutorizado() => _sesion.expirar();

  @override
  void dispose() {
    if (widget.sesion == null) _sesion.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: AppTablero.titulo,
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF8C1D18)),
      ),
      home: ListenableBuilder(
        listenable: _sesion,
        builder: (context, _) {
          final sesion = _sesion.sesion;
          if (sesion == null) return PantallaInicioSesion(estado: _sesion);
          return PantallaInicio(sesion: sesion, alCerrarSesion: _sesion.cerrar);
        },
      ),
    );
  }
}
