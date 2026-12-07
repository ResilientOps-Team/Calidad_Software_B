# Plantilla de postmortem sin culpa

Formato para registrar un incidente en `docs/postmortems/AAAA-MM-DD-<incidente>.md`. El postmortem
es **sin culpa**: describe qué falló en el sistema y en el proceso, no quién se equivocó. Por eso
usa roles o grupos (G1 … G5) en lugar de nombres de personas.

## Guía para facilitar la reunión (30 a 45 minutos)

Sugerencias para conducir la conversación:

1. **Punto de partida:** el issue con la plantilla **Incidente**, que ya trae inicio y fin,
   impacto, línea de tiempo y evidencia.
2. **Hechos antes que juicios:** primero se reconstruye la línea de tiempo con las fuentes
   (alertas, `trace_id`, paneles de Grafana, registro de la simulación) y después se buscan las
   causas.
3. **Preguntas sobre el cómo, no sobre el quién:** por ejemplo, "¿cómo llegó una conexión vieja
   al pool?" en lugar de "¿quién no reintentó?".
4. **Las causas están en el sistema o en el proceso:** si la respuesta es "alguien se equivocó",
   conviene preguntar qué permitió que ocurriera.
5. **Cierre con acciones:** cada acción lleva un grupo responsable, un issue y una fecha, para que
   tenga dueño.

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

Las acciones quedan a cargo del grupo indicado en cada fila (ver PAD-24, MOT-20, EVT-19 y APP-20).

## 7. Evidencia

Enlaces al registro de la simulación, a los paneles de Grafana, a los logs y al runbook.