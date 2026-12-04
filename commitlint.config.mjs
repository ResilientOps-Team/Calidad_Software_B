// Reglas de Conventional Commits del equipo (ver CONTRIBUTING.md).
export default {
  extends: ['@commitlint/config-conventional'],
  rules: {
    'type-enum': [
      2,
      'always',
      ['feat', 'fix', 'test', 'refactor', 'docs', 'ci', 'build', 'perf', 'chore', 'style', 'revert'],
    ],
    // Advertencia (no error) mientras el equipo se adapta a los ámbitos acordados.
    'scope-enum': [
      1,
      'always',
      ['chasis', 'padron', 'motor', 'eventos', 'notificaciones', 'tablero', 'e2e', 'deploy',
        'docs', 'ci', 'plataforma', 'proyecto'],
    ],
    // La descripción empieza en minúscula (siglas como CSV o DNI se permiten); por ahora solo advierte.
    'subject-case': [1, 'never', ['sentence-case', 'start-case', 'pascal-case', 'upper-case']],
    'header-max-length': [2, 'always', 100],
  },
};
