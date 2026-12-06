-- PLT-14 · Base de la plataforma (G1): tabla de latidos para comprobar que el cluster acepta
-- lecturas y escrituras, también con un nodo caído (scripts/probar-caida-nodo.sh).

CREATE DATABASE IF NOT EXISTS plataforma;
ALTER DATABASE plataforma CONFIGURE ZONE USING num_replicas = 3;

CREATE TABLE IF NOT EXISTS plataforma.latidos (
    id        UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    origen    STRING      NOT NULL,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT now()
);
