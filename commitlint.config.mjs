// Reglas de Conventional Commits del equipo (ver CONTRIBUTING.md).
export default {
  extends: ['@commitlint/config-conventional'],
  // Los commits de Dependabot no los escribe el equipo. Su encabezado ya sigue la convención por
  // `commit-message` en .github/dependabot.yml, pero al agrupar varias actualizaciones el cuerpo
  // trae enlaces de más de 100 caracteres. Se reconocen por la firma que agrega Dependabot.
  // Los merges con el mensaje automático de Git se siguen ignorando (defaultIgnores).
  ignores: [(mensaje) => /^Signed-off-by: dependabot\[bot\] <support@github\.com>$/m.test(mensaje)],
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
