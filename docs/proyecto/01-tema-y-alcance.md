# 1. Tema y alcance

## 1.1 Tema

> **ATED-Perú: plataforma de microservicios que unifica datos dispersos del Estado, los procesa
> de forma distribuida en tres nodos regionales y los convierte en indicadores y acciones
> masivas, con un pipeline de calidad end-to-end.**

No construimos "un sistema más para un ministerio". Construimos una pieza del **acelerador
transversal** que describe el video: una base común (chasis + estándares + datos distribuidos)
sobre la que cualquier ministerio podría montar servicios, y la demostramos con tres casos de uso
tomados directamente del video.

## 1.2 Problemas del video → respuesta del proyecto

| Lo que dice el video | Respuesta en ATED-Perú | Dónde se ve |
|----------------------|------------------------|-------------|
| "150 bases de datos distintas en un solo ministerio"; apellidos bien escritos en una y mal en otra; paterno y materno juntos o separados | **Padrón Único**: importa fuentes de varios "ministerios", normaliza y deduplica personas con un motor de coincidencias | `padron-ciudadano` (Java) + `motor-coincidencias` (C++) |
| "Detrás de una aspirina hay veinte datos": médico, especialidad, día, hora, posición → distrito, provincia, región | **Eventos con trazabilidad**: cada atención se enriquece automáticamente con ubigeo y datos derivados | `eventos-trazabilidad` (Python) |
| "Fresas para Japón": filtrar 2,8 millones de productores y avisar a 300 000 en segundos | **Notificaciones masivas**: segmentación + cola de mensajes + workers que escalan horizontalmente | `notificaciones` (Python) |
| "La data tiene que estar en tres lugares"; "poner la BD del MINSA en Lima frente al cinturón de fuego" | **Base de datos distribuida en 3 nodos** (norte, centro, sur). Si cae el nodo centro ("Lima") el sistema sigue funcionando | `deploy/` (Plataforma) |
| "Enchufes de 7 patitas a 3 voltios y de 12 patitas a 21 voltios": cada entidad inventa su propia pieza | **Chasis con estándares obligatorios** (health, logs, métricas, trazas, errores, seguridad) que los 4 stacks cumplen y que una prueba de conformidad verifica en CI | `chassis/` |
| "Escalabilidad horizontal: correr en 1, 2, 3 o 10 000 máquinas" | Servicios sin estado, réplicas con `docker compose --scale`, pruebas de carga | `deploy/`, módulo 7 |
| "Tableros de control para que la autoridad tome decisiones" | **Tablero de control** con indicadores por región y estado de los nodos | `app-tablero` (Flutter) |
| "Necesito que todo tenga trazabilidad" / "si se rompe un eslabón, todo sigue funcionando" | Trazas distribuidas, circuit breaker, health checks, SLIs/SLOs y postmortems | chasis, módulos 7 y 8 |
| "Una capa de seguridad a lo largo de todos los niveles" | JWT en todas las APIs no públicas, escaneo de dependencias, SBOM, sin secretos en el código | chasis, módulo 7 |

## 1.3 Objetivos

1. **Producto mínimo funcional** que recorra el flujo completo: importar datos dispersos →
   padrón único → eventos enriquecidos → indicadores → campaña de notificación masiva.
2. **Pipeline de calidad end-to-end** que cubra los 8 módulos del curso en los 4 stacks
   (Python, C++, Flutter/Dart y Java/Spring Boot).
3. **Resiliencia demostrable en vivo**: apagar un nodo de base de datos y una réplica de servicio
   durante la sustentación sin perder el servicio.
4. **Progreso real verificable**: todo el trabajo queda en issues, PRs revisados, ejecuciones de CI,
   historial de SonarCloud y releases versionados.

## 1.4 Alcance

### Dentro del alcance

- 5 componentes desplegables (4 servicios backend + 1 app Flutter web) y el chasis compartido.
- Datos **sintéticos** generados por nosotros (nombres, DNI ficticios, productores, atenciones) y el
  catálogo público de ubigeos del INEI.
- Despliegue local reproducible con Docker Compose (una sola orden levanta todo).
- Base de datos distribuida de 3 nodos y broker de mensajes.
- Observabilidad: logs estructurados, métricas Prometheus, tableros Grafana, SLOs.

### Fuera del alcance

- Datos personales reales (Ley N.º 29733 de Protección de Datos Personales): **prohibido** subir
  datos reales al repositorio.
- Integración real con RENIEC, la Plataforma de Interoperabilidad del Estado u otras entidades.
- Despliegue en nube pública con costos (opcional y solo si hay créditos gratuitos).
- Envío real de correos o SMS: se usa un servidor SMTP de pruebas (Mailpit).
- Inteligencia artificial: el propio video advierte que primero va la "inteligencia natural".

## 1.5 Casos de uso de la demo

| ID | Caso de uso | Actor | Servicios |
|----|-------------|-------|-----------|
| CU-01 | Importar un CSV de un "ministerio" (MINAGRI, MINSA, PRODUCE simulados) | Operador de datos | padrón, motor |
| CU-02 | Consultar a un ciudadano en el padrón único y ver de qué fuentes proviene | Funcionario | padrón, app |
| CU-03 | Ver el reporte de calidad de datos (duplicados detectados, registros inconsistentes) | Funcionario | padrón, app |
| CU-04 | Registrar una atención médica ("aspirina") y ver los datos derivados | Establecimiento de salud | eventos |
| CU-05 | Ver indicadores por región / provincia / distrito | Autoridad | eventos, app |
| CU-06 | Lanzar una campaña: "productores de fresa de La Libertad y Arequipa" y ver su avance en tiempo real | Autoridad | notificaciones, padrón, app |
| CU-07 | Ver el estado de los 3 nodos y de los servicios | Operador de plataforma | todos, app |

## 1.6 Supuestos y decisiones abiertas

| # | Tema | Propuesta | Decide |
|---|------|-----------|--------|
| D-01 | Nombre definitivo del proyecto | ATED-Perú | Todos los grupos (votación) |
| D-02 | Número de grupos | 5 (ver [organización](03-organizacion-de-equipos.md); hay variantes para 4 y 6) | Coordinadores |
| D-03 | Base de datos distribuida | CockroachDB (alternativa: YugabyteDB) | Grupo Plataforma, registrado en ADR |
| D-04 | Broker de mensajes | RabbitMQ | Grupo Plataforma, registrado en ADR |
