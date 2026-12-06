# ADR 0004: RabbitMQ como broker de mensajes

- Estado: Propuesta
- Fecha: 2026-12-06

## Contexto
Las campañas segmentadas envían un mensaje por destinatario y deben escalar horizontalmente.
Los eventos registrados también se publican para otros consumidores (decisión D-04).

## Decisión
Usar RabbitMQ. `notificaciones` encola los mensajes, los workers los consumen y envían los
correos a Mailpit. `eventos-trazabilidad` publica `evento.registrado` (EVT-10).

## Consecuencias
- El envío es asíncrono y el número de workers se configura con `ATED_WORKERS`.
- `traceparent` debe viajar en los mensajes para no perder la traza.
- El broker es un componente más que operar y observar.