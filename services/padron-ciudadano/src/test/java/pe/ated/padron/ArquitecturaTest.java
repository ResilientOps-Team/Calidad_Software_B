package pe.ated.padron;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;

import com.tngtech.archunit.core.importer.ImportOption;
import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchRule;

/**
 * Las capas del servicio: {@code api} → {@code application} → {@code domain}; {@code infra}
 * implementa los puertos de persistencia y nadie más la conoce.
 */
@AnalyzeClasses(packages = "pe.ated.padron", importOptions = ImportOption.DoNotIncludeTests.class)
class ArquitecturaTest {

  @ArchTest
  static final ArchRule elDominioNoConoceOtrasCapas =
      noClasses()
          .that()
          .resideInAPackage("..padron.domain..")
          .should()
          .dependOnClassesThat()
          .resideInAnyPackage("..padron.application..", "..padron.api..", "..padron.infra..")
          .allowEmptyShould(true);

  @ArchTest
  static final ArchRule elDominioNoUsaHttpSpringNiJdbc =
      noClasses()
          .that()
          .resideInAPackage("..padron.domain..")
          .should()
          .dependOnClassesThat()
          .resideInAnyPackage(
              "org.springframework..", "jakarta.servlet..", "jakarta.persistence..", "java.sql..",
              "javax.sql..", "com.fasterxml.jackson..")
          .allowEmptyShould(true);

  @ArchTest
  static final ArchRule laAplicacionNoConoceLaApi =
      noClasses()
          .that()
          .resideInAPackage("..padron.application..")
          .should()
          .dependOnClassesThat()
          .resideInAPackage("..padron.api..")
          .allowEmptyShould(true);

  @ArchTest
  static final ArchRule laAplicacionNoUsaJdbc =
      noClasses()
          .that()
          .resideInAPackage("..padron.application..")
          .should()
          .dependOnClassesThat()
          .resideInAnyPackage("java.sql..", "javax.sql..", "org.springframework.jdbc..")
          .allowEmptyShould(true);

  @ArchTest
  static final ArchRule soloElArranqueConoceInfra =
      noClasses()
          .that()
          .resideInAnyPackage("..padron.domain..", "..padron.application..", "..padron.api..")
          .should()
          .dependOnClassesThat()
          .resideInAPackage("..padron.infra..")
          .allowEmptyShould(true);
}
