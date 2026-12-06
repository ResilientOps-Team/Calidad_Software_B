-- PLT-14 · Bases lógicas y usuarios de cada componente.
-- Idempotente: se ejecuta en cada `docker compose up` desde el servicio db-init.
-- Modo --insecure (solo desarrollo): los usuarios no tienen contraseña.

-- Una base y un usuario por componente con estado (sección 2.4 de la arquitectura).
CREATE DATABASE IF NOT EXISTS padron;
CREATE DATABASE IF NOT EXISTS eventos;
CREATE DATABASE IF NOT EXISTS notificaciones;

CREATE USER IF NOT EXISTS padron;
CREATE USER IF NOT EXISTS eventos;
CREATE USER IF NOT EXISTS notificaciones;

-- Cada usuario administra solo su base: puede crear tablas, leer y escribir en ella.
GRANT ALL ON DATABASE padron TO padron;
GRANT ALL ON SCHEMA padron.public TO padron;
GRANT ALL ON DATABASE eventos TO eventos;
GRANT ALL ON SCHEMA eventos.public TO eventos;
GRANT ALL ON DATABASE notificaciones TO notificaciones;
GRANT ALL ON SCHEMA notificaciones.public TO notificaciones;
