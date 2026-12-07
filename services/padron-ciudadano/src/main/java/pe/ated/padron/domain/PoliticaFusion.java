package pe.ated.padron.domain;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.UUID;
import pe.ated.padron.domain.MotorCoincidencias.ParSimilar;
import pe.ated.padron.domain.MotorCoincidencias.RegistroComparable;

/**
 * Reglas para decidir qué registros son la misma persona (PAD-06).
 *
 * <ol>
 *   <li><b>Mismo DNI → misma persona</b>, sin consultar al motor.
 *   <li><b>Sin DNI</b> (en uno de los dos): son la misma persona si el motor da una similitud de
 *       nombres de al menos {@value #UMBRAL_SIMILITUD} <b>y</b> tienen la misma fecha de
 *       nacimiento. El motor no mira la fecha; comprobarla le corresponde a esta política.
 *   <li>Dos DNI distintos <b>nunca</b> se fusionan, aunque el motor los vea parecidos (homónimos).
 *   <li>Dos personas que ya estaban en el padrón no se fusionan entre sí aquí.
 * </ol>
 *
 * <p>Como la fecha debe coincidir, solo se consulta al motor por grupos de personas con la misma
 * fecha, y esos grupos se reparten en llamadas de a lo sumo {@link #TAMANO_MAXIMO_LOTE} registros
 * (el límite del motor) sin separar a quienes se comparan entre sí. Si una sola fecha reuniera más
 * registros que el máximo, se parte y se pierden las comparaciones entre las partes.
 */
public final class PoliticaFusion {

  /** Similitud mínima del motor para considerar dos nombres la misma persona. */
  public static final double UMBRAL_SIMILITUD = 0.92;

  /** Máximo de registros que acepta el motor en una llamada. */
  public static final int TAMANO_MAXIMO_LOTE = 10_000;

  private final MotorCoincidencias motor;
  private final int tamanoLote;

  public PoliticaFusion(MotorCoincidencias motor) {
    this(motor, TAMANO_MAXIMO_LOTE);
  }

  /**
   * @param tamanoLote cuántos registros caben en una llamada al motor (2 a {@value
   *     #TAMANO_MAXIMO_LOTE}); un lote más chico responde más rápido
   */
  public PoliticaFusion(MotorCoincidencias motor, int tamanoLote) {
    if (tamanoLote < 2 || tamanoLote > TAMANO_MAXIMO_LOTE) {
      throw new IllegalArgumentException(
          "el lote debe tener entre 2 y " + TAMANO_MAXIMO_LOTE + " registros");
    }
    this.motor = motor;
    this.tamanoLote = tamanoLote;
  }

  /**
   * Reparte los registros del lote entre personas.
   *
   * @param lote registros recién leídos
   * @param existentes personas del padrón que podrían coincidir con alguno (por ejemplo, las que
   *     tienen la misma fecha de nacimiento que algún registro sin DNI)
   * @throws MotorNoDisponibleException si hay que consultar al motor y no responde
   */
  public Consolidacion consolidar(List<RegistroFuente> lote, List<Ciudadano> existentes) {
    List<Nodo> nodos = new ArrayList<>();
    for (Ciudadano ciudadano : existentes) {
      nodos.add(Nodo.de(nodos.size(), ciudadano));
    }
    for (RegistroFuente registro : lote) {
      nodos.add(Nodo.de(nodos.size(), registro));
    }
    Componentes componentes = new Componentes(nodos);
    int rechazadas = unirPorDni(nodos, componentes);

    List<ParSimilar> pares = new ArrayList<>();
    int llamadas = 0;
    for (List<Nodo> bloque : bloquesParaElMotor(nodos, componentes)) {
      List<RegistroComparable> comparables = bloque.stream().map(Nodo::comparable).toList();
      pares.addAll(motor.agrupar(comparables, UMBRAL_SIMILITUD));
      llamadas++;
    }
    rechazadas += unirPorSimilitud(nodos, componentes, pares);
    return new Consolidacion(armarGrupos(nodos, componentes), rechazadas, llamadas);
  }

  private static int unirPorDni(List<Nodo> nodos, Componentes componentes) {
    Map<String, Nodo> primeroPorDni = new HashMap<>();
    int rechazadas = 0;
    for (Nodo nodo : nodos) {
      if (nodo.dni == null) {
        continue;
      }
      Nodo primero = primeroPorDni.putIfAbsent(nodo.dni, nodo);
      if (primero != null && !componentes.unir(primero.indice, nodo.indice)) {
        rechazadas++;
      }
    }
    return rechazadas;
  }

  /**
   * Agrupa por fecha de nacimiento y descarta lo que no necesita al motor: fechas con una sola
   * persona, fechas donde todos ya son la misma persona y fechas donde todos tienen DNI.
   */
  private List<List<Nodo>> bloquesParaElMotor(List<Nodo> nodos, Componentes componentes) {
    return empaquetarEnLotes(gruposComparablesPorFecha(nodos, componentes));
  }

  private static Map<LocalDate, List<Nodo>> porFechaDeNacimiento(List<Nodo> nodos) {
    Map<LocalDate, List<Nodo>> porFecha = new TreeMap<>();
    for (Nodo nodo : nodos) {
      if (nodo.fecha != null) {
        porFecha.computeIfAbsent(nodo.fecha, f -> new ArrayList<>()).add(nodo);
      }
    }
    return porFecha;
  }

  private static List<List<Nodo>> gruposComparablesPorFecha(
      List<Nodo> nodos, Componentes componentes) {
    List<List<Nodo>> comparables = new ArrayList<>();
    for (List<Nodo> grupo : porFechaDeNacimiento(nodos).values()) {
      if (hayQueComparar(grupo, componentes)) {
        comparables.add(grupo);
      }
    }
    return comparables;
  }

  private List<List<Nodo>> empaquetarEnLotes(List<List<Nodo>> grupos) {
    List<List<Nodo>> bloques = new ArrayList<>();
    List<Nodo> actual = new ArrayList<>();
    for (List<Nodo> grupo : grupos) {
      if (!actual.isEmpty() && actual.size() + grupo.size() > tamanoLote) {
        bloques.add(actual);
        actual = new ArrayList<>();
      }
      for (Nodo nodo : grupo) {
        actual.add(nodo);
        if (actual.size() == tamanoLote) {
          bloques.add(actual);
          actual = new ArrayList<>();
        }
      }
    }
    if (actual.size() >= 2) {
      bloques.add(actual);
    }
    return bloques;
  }

  private static boolean hayQueComparar(List<Nodo> grupo, Componentes componentes) {
    boolean haySinDni = grupo.stream().anyMatch(n -> n.dni == null);
    long personas = grupo.stream().map(n -> componentes.raiz(n.indice)).distinct().count();
    return haySinDni && personas >= 2;
  }

  private static int unirPorSimilitud(
      List<Nodo> nodos, Componentes componentes, List<ParSimilar> pares) {
    Map<String, Nodo> porId = new HashMap<>();
    nodos.forEach(n -> porId.put(n.id, n));
    // Los pares más parecidos primero: si un registro encaja con dos personas, gana la mejor.
    List<ParSimilar> ordenados =
        pares.stream()
            .sorted(
                Comparator.comparingDouble(ParSimilar::score)
                    .reversed()
                    .thenComparing(ParSimilar::a)
                    .thenComparing(ParSimilar::b))
            .toList();
    int rechazadas = 0;
    for (ParSimilar par : ordenados) {
      Nodo a = porId.get(par.a());
      Nodo b = porId.get(par.b());
      if (a == null || b == null || par.score() < UMBRAL_SIMILITUD) {
        continue;
      }
      if (a.fecha == null || !a.fecha.equals(b.fecha)) {
        continue;
      }
      if (!componentes.unir(a.indice, b.indice)) {
        rechazadas++;
      }
    }
    return rechazadas;
  }

  private static List<Consolidacion.Grupo> armarGrupos(List<Nodo> nodos, Componentes componentes) {
    Map<Integer, List<RegistroFuente>> registrosPorRaiz = new LinkedHashMap<>();
    for (Nodo nodo : nodos) {
      if (nodo.registro != null) {
        registrosPorRaiz
            .computeIfAbsent(componentes.raiz(nodo.indice), r -> new ArrayList<>())
            .add(nodo.registro);
      }
    }
    List<Consolidacion.Grupo> grupos = new ArrayList<>();
    registrosPorRaiz.forEach(
        (raiz, registros) ->
            grupos.add(new Consolidacion.Grupo(componentes.existente(raiz), registros)));
    return grupos;
  }

  /** Un registro del lote o una persona ya existente, tal como lo ve el motor. */
  private static final class Nodo {
    final int indice;
    final String id;
    final UUID ciudadano;
    final RegistroFuente registro;
    final String dni;
    final String nombres;
    final String apellidoPaterno;
    final String apellidoMaterno;
    final LocalDate fecha;

    private Nodo(
        int indice,
        UUID ciudadano,
        RegistroFuente registro,
        String dni,
        String nombres,
        String apellidoPaterno,
        String apellidoMaterno,
        LocalDate fecha) {
      this.indice = indice;
      this.id = "n" + indice;
      this.ciudadano = ciudadano;
      this.registro = registro;
      this.dni = dni;
      this.nombres = nombres;
      this.apellidoPaterno = apellidoPaterno;
      this.apellidoMaterno = apellidoMaterno;
      this.fecha = fecha;
    }

    static Nodo de(int indice, Ciudadano c) {
      return new Nodo(
          indice,
          c.id(),
          null,
          c.dni(),
          c.nombres(),
          c.apellidoPaterno(),
          c.apellidoMaterno(),
          c.fechaNacimiento());
    }

    static Nodo de(int indice, RegistroFuente r) {
      return new Nodo(
          indice,
          null,
          r,
          r.dni(),
          r.nombres(),
          r.apellidoPaterno(),
          r.apellidoMaterno(),
          r.fechaNacimiento());
    }

    RegistroComparable comparable() {
      return new RegistroComparable(id, nombres, apellidoPaterno, apellidoMaterno, fecha);
    }
  }

  /**
   * Unión-búsqueda que conserva dos invariantes por persona: a lo sumo un DNI y a lo sumo un
   * ciudadano ya existente. Una unión que los rompería se rechaza.
   */
  private static final class Componentes {
    private final int[] padre;
    private final String[] dni;
    private final UUID[] existente;

    Componentes(List<Nodo> nodos) {
      padre = new int[nodos.size()];
      dni = new String[nodos.size()];
      existente = new UUID[nodos.size()];
      for (Nodo nodo : nodos) {
        padre[nodo.indice] = nodo.indice;
        dni[nodo.indice] = nodo.dni;
        existente[nodo.indice] = nodo.ciudadano;
      }
    }

    int raiz(int indice) {
      int i = indice;
      while (padre[i] != i) {
        padre[i] = padre[padre[i]];
        i = padre[i];
      }
      return i;
    }

    UUID existente(int raiz) {
      return existente[raiz];
    }

    /** Une las personas de {@code a} y {@code b}; {@code false} si las reglas lo prohíben. */
    boolean unir(int a, int b) {
      int ra = raiz(a);
      int rb = raiz(b);
      if (ra == rb) {
        return true;
      }
      if (dni[ra] != null && dni[rb] != null && !dni[ra].equals(dni[rb])) {
        return false;
      }
      if (existente[ra] != null && existente[rb] != null) {
        return false;
      }
      // La raíz con el índice menor se conserva: el orden de los grupos sigue el del lote.
      int ganadora = Math.min(ra, rb);
      int perdedora = Math.max(ra, rb);
      padre[perdedora] = ganadora;
      if (dni[ganadora] == null) {
        dni[ganadora] = dni[perdedora];
      }
      if (existente[ganadora] == null) {
        existente[ganadora] = existente[perdedora];
      }
      return true;
    }
  }
}
