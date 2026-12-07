# Plantilla de postmortem sin culpa

Copia este archivo a `docs/postmortems/AAAA-MM-DD-<incidente>.md` y llénalo. Se escribe **sin
culpa**: describe qué falló en el sistema y en el proceso, no quién se equivocó. No pongas
nombres de personas; usa roles o grupos (G1 … G5).

## Cómo facilitar la reunión (30 a 45 minutos)

1. **Abre con el incidente ya registrado.** El issue con la plantilla **Incidente** trae inicio y
   fin, impacto, línea de tiempo y evidencia; sirve de punto de partida.
2. **Hechos antes que juicios.** Primero se reconstruye la línea de tiempo con las fuentes
   (alertas, `trace_id`, paneles de Grafana, registro de la simulación). Después se buscan causas.
3. **Pregunta "cómo", no "quién".** "¿Cómo llegó una conexión vieja al pool?" y no "¿quién no
   reintentó?".
4. **Una causa nunca es una persona.** Si la respuesta es "alguien se equivocó", pregunta qué del
   sistema o del proceso lo permitió.
5. **Cierra con acciones.** Cada acción tiene un grupo responsable, un issue y una fecha. Una
   acción sin dueño no cuenta.

---

# Postmortem · <título corto del incidente>

| | |
|---|---|
| **Fecha del incidente** | AAAA-MM-DD |
| **Issue del incidente** | #NN |
| **Severidad** | Aviso / Crítica (según el [runbook](../runbooks/caida-nodo-bd.md)) |
| **Estado** | Borrador / Revisado / Acciones cerradas |

## 1. Resumen

Dos o tres frases: qué pasó, cuánto duró y a quién afectó.

## 2. Impacto

| Qué | Dato |
|-----|------|
| Servicios afectados | |
| Usuarios o peticiones afectadas | |
| SLO incumplido | |
| Duración | |

## 3. Línea de tiempo

| Hora | Evento | Fuente (alerta, log con `trace_id`, panel) |
|------|--------|--------------------------------------------|
| | Inicio | |
| | Detección | |
| | Mitigación | |
| | Resolución | |

## 4. Causas

- **Causa raíz:**
- **Factores que contribuyeron:**
- **Por qué no se detectó antes:**

## 5. Qué salió bien, qué salió mal y dónde hubo suerte

- **Bien:**
- **Mal:**
- **Suerte:**

## 6. Acciones

| # | Acción | Grupo responsable | Issue | Fecha límite | Estado |
|---|--------|-------------------|-------|--------------|--------|
| 1 | | | #NN | AAAA-MM-DD | Pendiente |

Cada grupo cierra las acciones que le tocan (PAD-24, MOT-20, EVT-19 y APP-20).

## 7. Evidencia

Enlaces al registro de la simulación, a los paneles de Grafana, a los logs y al runbook.